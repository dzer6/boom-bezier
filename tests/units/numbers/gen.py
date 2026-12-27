"""Numbers as text and what they are, for tests/units/numbers/main.rt: random and tricky decimals, hexadecimal floats, integers in
the digits of several scripts, and texts that are no numbers. Each line is D (a double) or I (a 32-bit integer), the text, and the bits
or the value, "none" when it is no number, between tabs. The values are exact fractions, rounded once. usage: gen.py OUT"""
import random
import re
import struct
import sys
import unicodedata
from fractions import Fraction

HEX = '0123456789abcdefABCDEF'
ZEROS = [0x30, 0x660, 0x6F0, 0x966, 0xE50, 0xFF10, 0x1040, 0xA620]
DECIMAL = re.compile(r'(\d*)\.?(\d*)(?:[eE]([+-]?\d+))?', re.ASCII)
HEXADECIMAL = re.compile(r'0[xX]([0-9a-fA-F]*)\.?([0-9a-fA-F]*)[pP]([+-]?\d+)', re.ASCII)
r = random.Random(4242)


def bits(value):
    return format(struct.unpack('<Q', struct.pack('<d', value))[0], 'x')


def rounded(digits, base, exponent):
    """digits x base^exponent as the nearest double."""
    if digits == 0 or exponent < -5000:
        return 0.0
    if exponent > 5000:
        return float('inf')
    try:
        return float(Fraction(digits) * Fraction(base) ** exponent)
    except OverflowError:
        return float('inf')


def double(text):
    text = text.strip(''.join(map(chr, range(33))))
    negative = text[:1] == '-'
    text = text[1:] if text[:1] in ('+', '-') and text else text
    if text == 'NaN':
        return '7ff8000000000000'
    if text == 'Infinity':
        value = float('inf')
    else:
        body = text[:-1] if text[-1:] in tuple('fFdD') else text
        if match := HEXADECIMAL.fullmatch(body):
            whole, part, power = match.groups()
            if not whole + part:
                return 'none'
            value = rounded(int(whole + part, 16), 2, int(power) - 4 * len(part))
        elif (match := DECIMAL.fullmatch(body)) and match[1] + match[2]:
            whole, part, power = match.groups()
            value = rounded(int(whole + part), 10, int(power or 0) - len(part))
        else:
            return 'none'
    return bits(-value if negative else value)


def integer(text):
    digits = text[1:] if text[:1] in ('+', '-') and text else text
    # (a digit above U+FFFF is none)
    if not digits or any(unicodedata.category(c) != 'Nd' or ord(c) > 0xFFFF for c in digits):
        return 'none'
    value = int(''.join(str(unicodedata.digit(c)) for c in digits)) * (-1 if text[0] == '-' else 1)
    return str(value) if -2 ** 31 <= value < 2 ** 31 else 'none'


def hex_digits(count):
    return ''.join(r.choice(HEX) for _ in range(count))


def doubles():
    yield from ['0x1p1', '0x1p-3', '0x1.8p1', '-0x1p0', '+0x.8p1', '0x1.p1', '0x.p1', '0xp1', '0x1', '0x1p', '0x1p+', '0X1P1', '0x1p1f',
                '0x1p1D', '0x1p-1074', '0x1p-1075', '0x1.0000000000001p-1075', '0x1.fffffffffffff8p1023', '0x1.fffffffffffff7ffp1023',
                '0x1p1024', '0x0p0', '-0x0p0', '0x0.0000000000001p-1022', '0x1.00000000000008p0', '0x1.00000000000018p0',
                '0x1.000000000000080000000000000001p0', ' 0x1p1 ', '0x1p99999999999999', '0x1p-99999999999', '1e400', '-1e-400', '0x1g1',
                '0x1p1.5', '0x1_0p1', '.5', '5.', '.', '', '-', '1e', 'e5', '1e5f', '1_0', 'NaN', '-NaN', '-Infinity', 'inf', 'nan', '0xp', '0x',
                '4.9e-324', '2.4703282292062327e-324', '2.4703282292062328e-324', '1.7976931348623158e308', '1.7976931348623159e308', '-0.0']
    for _ in range(20000):
        yield (r.choice(['', '', '', '-']) + r.choice(['0x', '0X']) + hex_digits(r.randrange(18))
               + r.choice(['', '.' + hex_digits(r.randrange(18)), '.' + hex_digits(r.randrange(18))]) + r.choice('pP')
               + r.choice(['', '+', '-']) + str(r.randrange(r.choice([80, 80, 80, 1200]))) + r.choice(['', '', '', '', '', '', '', 'f']))
    for _ in range(2000):   # near the smallest and the largest numbers
        power = r.choice([-1020 - r.randrange(90), 1000 + r.randrange(30)])
        yield f'0x{hex_digits(1 + r.randrange(16))}.{hex_digits(r.randrange(16))}p{power}'
    for _ in range(5000):
        yield f'{r.choice(["", "-"])}{r.randrange(10 ** r.randrange(1, 20))}.{r.randrange(10 ** r.randrange(1, 20))}e{r.randrange(-345, 310)}'


def integers():
    yield from ['\u0663', '-\u0661\u0662', '+\u0669', '\uFF11\uFF12', '1\u0662', '\u0660\u0660\u0660\u0667', '2147483647', '-2147483648',
                '2147483648', '-2147483649', '-', '+', '', '\u0663a', '\U0001D7CE', '\u00b2']
    for _ in range(3000):
        zero = r.choice(ZEROS)
        yield r.choice(['', '', '', '', '-']) + ''.join(
            chr((zero if r.randrange(6) else r.choice(ZEROS)) + r.randrange(10)) for _ in range(1 + r.randrange(11)))


if __name__ == '__main__':
    with open(sys.argv[1], 'w', encoding='utf-8', newline='') as out:
        for text in doubles():
            out.write(f'D\t{text}\t{double(text)}\n')
        for text in integers():
            out.write(f'I\t{text}\t{integer(text)}\n')

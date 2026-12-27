#!/bin/bash
# Launches the Rattle build box: one-time spot m7i.8xlarge (32 vCPU, 128 GiB), Ubuntu 24.04 amd64,
# SSH key ~/.ssh/boom-bezier-aws, security group boom-bezier-ssh (port 22 from one IP).
# Safety: shutdown -h +720 in user data, and shutdown = terminate, so it is gone after 12 h at most.
# The account is read from tools/aws.env (git-ignored) or the environment: AWS_PROFILE, AWS_REGION, BOOM_SUBNET (a public
# subnet) and BOOM_AMI (an Ubuntu 24.04 amd64 image of that region).
# usage: [BOOM_TYPE=m7i.4xlarge] tools/aws-launch.sh   (prints the instance id)
set -euo pipefail
env=$(dirname "$0")/aws.env; [ ! -f "$env" ] || . "$env"
P="--profile ${AWS_PROFILE:?} --region ${AWS_REGION:?}"
SG=$(aws $P ec2 describe-security-groups --filters Name=group-name,Values=boom-bezier-ssh --query "SecurityGroups[0].GroupId" --output text)
ud=$(mktemp)
printf '#!/bin/bash\nshutdown -h +720 "boom-bezier: 12 h hard stop"\n' > "$ud"
aws $P ec2 run-instances --image-id "${BOOM_AMI:?}" --instance-type "${BOOM_TYPE:-m7i.8xlarge}" --key-name boom-bezier \
  --security-group-ids "$SG" --subnet-id "${BOOM_SUBNET:?}" \
  --instance-market-options "MarketType=spot,SpotOptions={SpotInstanceType=one-time,InstanceInterruptionBehavior=terminate,MaxPrice=0.85}" \
  --instance-initiated-shutdown-behavior terminate \
  --block-device-mappings "DeviceName=/dev/sda1,Ebs={VolumeSize=200,VolumeType=gp3,Iops=6000,Throughput=500,DeleteOnTermination=true,Encrypted=true}" \
  --metadata-options HttpTokens=required,HttpEndpoint=enabled \
  --user-data "file://$ud" \
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=boom-bezier-rattle}]" "ResourceType=volume,Tags=[{Key=Name,Value=boom-bezier-rattle}]" \
  --query "Instances[0].InstanceId" --output text
rm -f "$ud"

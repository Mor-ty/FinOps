import boto3
import datetime
import pandas as pd
from dateutil.relativedelta import relativedelta

#######################################
# 6 FinOps Monitoring Functions
#######################################

import boto3
import pandas as pd
import datetime
from dateutil.relativedelta import relativedelta

# 1) Get AWS cost summary by service
def get_cost_summary(start_date: str, end_date: str):
    ce = boto3.client('ce', region_name='us-east-1')
    resp = ce.get_cost_and_usage(
        TimePeriod={'Start': start_date, 'End': end_date},
        Granularity='MONTHLY',
        Metrics=['UnblendedCost'],
        GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
    )
    rows = []
    for r in resp.get('ResultsByTime', []):
        for g in r.get('Groups', []):
            rows.append({
                'service': g['Keys'][0],
                'cost': float(g['Metrics']['UnblendedCost']['Amount'])
            })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.groupby('service', as_index=False)['cost'].sum().sort_values('cost', ascending=False)


# 2) Cost by service for last 3 months
def cost_by_service_last_3_months():
    end = datetime.date.today()  # Today
    start = end - relativedelta(months=3)
    start_str = start.strftime('%Y-%m-%d')
    end_str = end.strftime('%Y-%m-%d')
    return get_cost_summary(start_str, end_str)


# 3) Unused EBS volumes (older than N days)
def list_unused_ebs_volumes(older_than_days=7, region_name="us-east-1"):
    ec2 = boto3.client('ec2', region_name=region_name)
    cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=older_than_days)
    rows = []
    for v in ec2.describe_volumes(Filters=[{'Name': 'status', 'Values': ['available']}]).get('Volumes', []):
        if v['CreateTime'].replace(tzinfo=None) < cutoff:
            rows.append({'VolumeId': v['VolumeId'], 'SizeGiB': v['Size'], 'CreateTime': v['CreateTime'].isoformat()})
    return pd.DataFrame(rows)


# 4) Underutilized EC2 instances (low CPU)
def identify_underutilized_ec2(threshold_cpu=10, period_days=14, region_name="us-east-1"):
    ec2 = boto3.client('ec2', region_name=region_name)
    cw = boto3.client('cloudwatch', region_name=region_name)
    instances = ec2.describe_instances(Filters=[{'Name': 'instance-state-name', 'Values': ['running']}])
    start, end = datetime.datetime.utcnow() - datetime.timedelta(days=period_days), datetime.datetime.utcnow()
    rows = []
    for res in instances.get('Reservations', []):
        for inst in res.get('Instances', []):
            iid = inst['InstanceId']
            metrics = cw.get_metric_statistics(
                Namespace='AWS/EC2',
                MetricName='CPUUtilization',
                Dimensions=[{'Name': 'InstanceId', 'Value': iid}],
                StartTime=start,
                EndTime=end,
                Period=86400,
                Statistics=['Average']
            )
            datapoints = metrics.get('Datapoints', [])
            if datapoints:
                avg_cpu = sum(dp['Average'] for dp in datapoints) / len(datapoints)
                if avg_cpu < threshold_cpu:
                    rows.append({
                        'InstanceId': iid,
                        'InstanceType': inst['InstanceType'],
                        'AverageCPU': round(avg_cpu, 2)
                    })
    return pd.DataFrame(rows)


# 5) S3 bucket size + object count
def s3_storage_insights(bucket_prefix=None, max_buckets=20):
    s3 = boto3.client('s3')
    rows = []
    for b in s3.list_buckets().get('Buckets', [])[:max_buckets]:
        name = b['Name']
        if bucket_prefix and not name.startswith(bucket_prefix):
            continue
        size, count = 0, 0
        paginator = s3.get_paginator('list_objects_v2')
        try:
            for page in paginator.paginate(Bucket=name):
                for obj in page.get('Contents', []):
                    size += obj['Size']
                    count += 1
        except Exception as e:
            rows.append({'Bucket': name, 'Error': str(e)})
            continue
        rows.append({'Bucket': name, 'SizeBytes': size, 'ObjectCount': count})
    return pd.DataFrame(rows)


# 6) Orphaned snapshots & Elastic IPs
def orphaned_snapshots_and_elastic_ips(region_name="us-east-1"):
    ec2 = boto3.client('ec2', region_name=region_name)

    snaps = ec2.describe_snapshots(OwnerIds=['self']).get('Snapshots', [])
    amis = ec2.describe_images(Owners=['self']).get('Images', [])
    used_snap_ids = {bdm['Ebs']['SnapshotId']
                     for ami in amis for bdm in ami.get('BlockDeviceMappings', []) if 'Ebs' in bdm and 'SnapshotId' in bdm['Ebs']}
    orphaned = [{'SnapshotId': s['SnapshotId'], 'VolumeSize': s['VolumeSize']} for s in snaps if s['SnapshotId'] not in used_snap_ids]

    eips = ec2.describe_addresses().get('Addresses', [])
    unattached = [{'PublicIp': e['PublicIp']} for e in eips if 'InstanceId' not in e and 'AssociationId' not in e]

    return pd.DataFrame(orphaned), pd.DataFrame(unattached)

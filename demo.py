import boto3
import datetime
import pandas as pd
from dateutil.relativedelta import relativedelta
import boto3
from datetime import datetime, timedelta

# # Define a 1-day window
# start_date = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
# end_date = datetime.utcnow().strftime("%Y-%m-%d")

# ce = boto3.client('ce', region_name='us-east-1')

# resp = ce.get_cost_and_usage(
#     TimePeriod={'Start': start_date, 'End': end_date},
#     Granularity='DAILY',   # must be DAILY or MONTHLY
#     Metrics=['UnblendedCost'],
#     GroupBy=[{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
# )




# ec2 = boto3.client('ec2', region_name='us-west-1')
# cutoff = datetime.utcnow() - timedelta(days=30)
# print(ec2.describe_volumes()['Volumes'][0])




# ec2 = boto3.client('ec2', region_name='us-west-1')
# cw = boto3.client('cloudwatch', region_name='us-west-1')
# instances = ec2.describe_instances()
# end = datetime.utcnow()
# start = end - timedelta(days=2)
# cutoff = datetime.utcnow() - timedelta(days=30)
# #print(instances)         #i-0d5bed59366fffd07
# metrics = cw.get_metric_statistics(
#         Namespace='AWS/EC2',
#         MetricName='CPUUtilization',
#         Dimensions=[{'Name': 'InstanceId', 'Value': 'i-0d5bed59366fffd07'}],
#         StartTime=start,
#         EndTime=end,
#         Period=86400,
#         Statistics=['Average']
# )
# datapoints = metrics.get('Datapoints', [])
# print(datapoints)            
'''Period=86400 → CloudWatch aggregates one datapoint per 24 hours.

If your StartTime and EndTime cover less than 24 hours, CloudWatch will return only 1 datapoint.

Even if you cover multiple days, you may still get fewer points if metrics are sparse or the instance was stopped/idle.
'''

'''
Monitoring S3 storage via this function is necessary in FinOps 
because it provides visibility, accountability, and optimization opportunities,
which are the core pillars of FinOps.
'''

ec2 = boto3.client('ec2')

    # Orphaned snapshots
snapshots = ec2.describe_snapshots(OwnerIds=['self']).get('Snapshots', [])
images = ec2.describe_images(Owners=['self']).get('Images', [])
print(snapshots)
print(images)
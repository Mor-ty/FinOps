import streamlit as st
import pandas as pd
import plotly.express as px
from finops_monitor import (
    cost_by_service_last_3_months,
    list_unused_ebs_volumes,
    identify_underutilized_ec2,
    s3_storage_insights,
    orphaned_snapshots_and_elastic_ips
)

st.set_page_config(page_title='AWS FinOps Monitor', layout='wide')
st.title('AWS FinOps Monitor — Automated Checks')

st.sidebar.header('Actions')
if st.sidebar.button('Refresh all'):
    st.experimental_rerun()

# COST
st.header('Cost: Last 3 Months by Service')
with st.spinner('Fetching cost data...'):
    try:
        df_cost = cost_by_service_last_3_months()
    except Exception as e:
        st.error('Error fetching cost: ' + str(e))
        df_cost = pd.DataFrame()

if not df_cost.empty:
    fig = px.bar(df_cost, x='service', y='cost', title='Cost by Service (last 3 months)')
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(df_cost)
else:
    st.info('No cost data available or insufficient permissions for Cost Explorer')

# EBS
st.header('EBS: Unattached Volumes (older than threshold)')
older_days = st.slider('Older than (days)', 1, 90, 7)
with st.spinner('Checking EBS...'):
    df_ebs = list_unused_ebs_volumes(older_than_days=older_days)

if not df_ebs.empty:
    st.dataframe(df_ebs)
else:
    st.write('No detached volumes found older than the threshold.')

# EC2 underutilized
st.header('EC2: Underutilized Instances (CPU)')
cpu_threshold = st.slider('CPU Utilization threshold (%)', 1, 50, 10)
period_days = st.number_input('Lookback days', 3, 90, 14)
with st.spinner('Analysing EC2...'):
    df_ec2 = identify_underutilized_ec2(threshold_cpu=cpu_threshold, period_days=period_days)

if not df_ec2.empty:
    st.dataframe(df_ec2)
    st.warning('Consider rightsizing, scheduling stop/start, or use autoscaling')
else:
    st.write('No underutilized instances found or insufficient metrics available.')

# S3
st.header('S3: Bucket storage overview')
bucket_prefix = st.text_input('Bucket name prefix (optional)')
with st.spinner('Scanning buckets... (may take time)'):
    df_s3 = s3_storage_insights(bucket_prefix=bucket_prefix)

if not df_s3.empty:
    st.dataframe(df_s3[['Bucket','SizeBytes','ObjectCount']])
    # show top buckets by size
    top = df_s3.sort_values('SizeBytes', ascending=False).head(10)
    if not top.empty:
        fig2 = px.bar(top, x='Bucket', y='SizeBytes', title='Top buckets by size')
        st.plotly_chart(fig2, use_container_width=True)
else:
    st.write('No bucket data available or access denied for some buckets.')

# Snapshots & EIPs
st.header('Snapshots & Elastic IPs')
with st.spinner('Checking snapshots and EIPs...'):
    df_snaps, df_eips = orphaned_snapshots_and_elastic_ips()

if not df_snaps.empty:
    st.subheader('Potential orphan snapshots')
    st.dataframe(df_snaps)
else:
    st.write('No orphan snapshots discovered.')

if not df_eips.empty:
    st.subheader('Unattached Elastic IPs')
    st.dataframe(df_eips)
else:
    st.write('No unattached Elastic IPs found.')

st.markdown('---')
st.markdown('**Notes:** Ensure your AWS credentials allow Cost Explorer, EC2, S3, CloudWatch, and snapshot describe access. Running these queries at scale may require pagination and rate-limit handling in production.')

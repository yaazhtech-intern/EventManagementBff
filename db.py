import os
import boto3
from dotenv import load_dotenv
load_dotenv()
def get_dynamodb():
 return boto3.resource(
 "dynamodb",
 region_name=os.getenv("AWS_REGION", "ap-south-1"),
 endpoint_url=os.getenv("DYNAMODB_ENDPOINT"), # None means real AWS
 )
dynamodb = get_dynamodb()
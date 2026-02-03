#!/bin/bash
set -e

# Deployment script for Brew Site

echo "Building Docker image..."
docker build -t brew-site:latest ..

# Get AWS account ID and region
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=${AWS_REGION:-us-east-1}
ECR_REPO="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/brew-site"

echo "Logging into ECR..."
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_REPO

echo "Tagging image..."
docker tag brew-site:latest ${ECR_REPO}:latest

echo "Pushing image to ECR..."
docker push ${ECR_REPO}:latest

echo "Updating ECS service..."
aws ecs update-service \
    --cluster brew-cluster \
    --service $(aws ecs list-services --cluster brew-cluster --query 'serviceArns[0]' --output text | xargs basename) \
    --force-new-deployment \
    --region $AWS_REGION

echo "Deployment initiated! Check AWS Console for status."

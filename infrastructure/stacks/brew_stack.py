from aws_cdk import (
    Duration,
    RemovalPolicy,
    Stack,
    aws_ec2 as ec2,
    aws_ecr as ecr,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_rds as rds,
    aws_secretsmanager as secretsmanager,
)
from constructs import Construct


class BrewStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # VPC with 2 AZs
        vpc = ec2.Vpc(
            self, "BrewVpc",
            max_azs=2,
            nat_gateways=1,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24,
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS,
                    cidr_mask=24,
                ),
            ],
        )

        # Database credentials in Secrets Manager
        db_credentials = secretsmanager.Secret(
            self, "BrewDbCredentials",
            secret_name="brew-site/db-credentials",
            generate_secret_string=secretsmanager.SecretStringGenerator(
                secret_string_template='{"username": "brew_admin"}',
                generate_string_key="password",
                exclude_characters="/@\"'\\",
                exclude_punctuation=True,
                password_length=32,
            ),
        )

        # Django secret key
        django_secret = secretsmanager.Secret(
            self, "DjangoSecretKey",
            secret_name="brew-site/django-secret",
            generate_secret_string=secretsmanager.SecretStringGenerator(
                exclude_punctuation=True,
                password_length=50,
            ),
        )

        # Security group for RDS
        db_security_group = ec2.SecurityGroup(
            self, "DbSecurityGroup",
            vpc=vpc,
            description="Security group for Brew RDS",
            allow_all_outbound=True,
        )

        # RDS PostgreSQL
        database = rds.DatabaseInstance(
            self, "BrewDatabase",
            engine=rds.DatabaseInstanceEngine.postgres(
                version=rds.PostgresEngineVersion.VER_15
            ),
            instance_type=ec2.InstanceType.of(
                ec2.InstanceClass.T3, ec2.InstanceSize.MICRO
            ),
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[db_security_group],
            database_name="brew_db",
            credentials=rds.Credentials.from_secret(db_credentials),
            multi_az=False,
            allocated_storage=20,
            max_allocated_storage=100,
            deletion_protection=False,
            removal_policy=RemovalPolicy.DESTROY,
            backup_retention=Duration.days(7),
        )

        # ECR Repository
        ecr_repo = ecr.Repository(
            self, "BrewEcrRepo",
            repository_name="brew-site",
            removal_policy=RemovalPolicy.DESTROY,
            empty_on_delete=True,
        )

        # ECS Cluster
        cluster = ecs.Cluster(
            self, "BrewCluster",
            vpc=vpc,
            cluster_name="brew-cluster",
        )

        # Fargate Service with ALB
        fargate_service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self, "BrewFargateService",
            cluster=cluster,
            cpu=256,
            memory_limit_mib=512,
            desired_count=1,
            task_image_options=ecs_patterns.ApplicationLoadBalancedTaskImageOptions(
                image=ecs.ContainerImage.from_ecr_repository(ecr_repo, tag="latest"),
                container_port=8000,
                environment={
                    "DJANGO_DEBUG": "False",
                    "DJANGO_ALLOWED_HOSTS": "*",
                    "DB_NAME": "brew_db",
                    "DB_HOST": database.db_instance_endpoint_address,
                    "DB_PORT": database.db_instance_endpoint_port,
                },
                secrets={
                    "DB_USER": ecs.Secret.from_secrets_manager(db_credentials, "username"),
                    "DB_PASSWORD": ecs.Secret.from_secrets_manager(db_credentials, "password"),
                    "DJANGO_SECRET_KEY": ecs.Secret.from_secrets_manager(django_secret),
                },
            ),
            public_load_balancer=True,
            assign_public_ip=False,
        )

        # Allow ECS tasks to connect to RDS
        db_security_group.add_ingress_rule(
            peer=fargate_service.service.connections.security_groups[0],
            connection=ec2.Port.tcp(5432),
            description="Allow ECS tasks to connect to RDS",
        )

        # Auto-scaling
        scaling = fargate_service.service.auto_scale_task_count(
            min_capacity=1,
            max_capacity=3,
        )

        scaling.scale_on_cpu_utilization(
            "CpuScaling",
            target_utilization_percent=70,
            scale_in_cooldown=Duration.seconds(60),
            scale_out_cooldown=Duration.seconds(60),
        )

        # Health check configuration
        fargate_service.target_group.configure_health_check(
            path="/",
            healthy_http_codes="200,301,302",
            interval=Duration.seconds(30),
            timeout=Duration.seconds(10),
        )

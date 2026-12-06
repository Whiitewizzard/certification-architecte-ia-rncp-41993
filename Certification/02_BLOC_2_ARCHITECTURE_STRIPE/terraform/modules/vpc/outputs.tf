output "vpc_id" {
  description = "ID of the main VPC"
  value       = aws_vpc.main.id
}

output "vpc_cidr_block" {
  description = "CIDR block of the main VPC"
  value       = aws_vpc.main.cidr_block
}

output "public_subnet_ids" {
  description = "IDs of the 3 public subnets"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "IDs of the 3 private app subnets"
  value       = aws_subnet.private[*].id
}

output "private_subnet_cidrs" {
  description = "CIDR blocks of the 3 private app subnets (used by SGs)"
  value       = aws_subnet.private[*].cidr_block
}

output "database_subnet_ids" {
  description = "IDs of the 3 database subnets (isolated from internet)"
  value       = aws_subnet.database[*].id
}

output "nat_gateway_ids" {
  description = "IDs of the 3 NAT Gateways (1 per AZ)"
  value       = aws_nat_gateway.main[*].id
}

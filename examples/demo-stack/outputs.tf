# Author: Ayomide Olaniran Timothy (@Ayomide9ja)

output "bucket_arn" {
  description = "ARN of the demo artifacts bucket."
  value       = aws_s3_bucket.artifacts.arn
}

---
id: example.terraform-auto-approve
severity: block
enabled: true
detectors: command:terraform-auto-approve
---
Do not use `-auto-approve`. Run `terraform plan -out=tfplan`, show the result, then run `terraform apply tfplan`.

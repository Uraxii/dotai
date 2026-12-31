---
id: example.terraform-destroy
severity: block
enabled: true
detectors: command:terraform-destroy
---
This deletes real infrastructure. Run `terraform plan -destroy` first and show the result.
If it is still necessary, run the command again. The user then decides.

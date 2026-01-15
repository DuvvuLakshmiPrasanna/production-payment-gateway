cd "c:\Users\prasa\OneDrive\Documents\production-payment-gateway"
$headers = @{'X-Api-Key'='key_test_abc123'; 'X-Api-Secret'='secret_test_xyz789'}
$logs = Invoke-WebRequest -Uri 'http://localhost:8000/api/v1/webhooks?limit=10' -Headers $headers -UseBasicParsing | ConvertFrom-Json
Write-Host "Total webhook logs: $($logs.total)"
Write-Host "Sample webhook logs:"
$logs.data | ForEach-Object { Write-Host "  - Event: $($_.event), Status: $($_.status), Attempts: $($_.attempts)" }

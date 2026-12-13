param([Parameter(Mandatory)][string]$Bundle)
$ErrorActionPreference = 'Stop'
foreach ($pair in @(@('root.pem','Root'),@('issuer.pem','CA'))) {
    $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2 (Join-Path $Bundle $pair[0])
    $store = New-Object System.Security.Cryptography.X509Certificates.X509Store ($pair[1], 'CurrentUser')
    $store.Open('ReadWrite')
    try { $store.Add($cert); Write-Output "Installed $($cert.Subject) [$($cert.Thumbprint)] in CurrentUser\$($pair[1])" }
    finally { $store.Close() }
}
python "$PSScriptRoot/windows-client.py" $Bundle
exit $LASTEXITCODE

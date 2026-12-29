param(
    [Parameter(Mandatory)][string]$Path,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedSha256,
    [switch]$AllowUnsignedTrial
)
$ErrorActionPreference = 'Stop'
# A Windows PowerShell child can inherit module paths from PowerShell 7.
Import-Module "$PSHOME\Modules\Microsoft.PowerShell.Utility" -ErrorAction Stop
Import-Module "$PSHOME\Modules\Microsoft.PowerShell.Security" -ErrorAction Stop
$file = Get-Item -LiteralPath $Path
if ($file.PSIsContainer -or $file.Extension -ne '.exe') { throw 'Expected an installer executable' }
$hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash
if ($hash -ne $ExpectedSha256) { throw 'SHA256 mismatch' }
$signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
if ($signature.Status -eq 'Valid') {
    Write-Output "Signer: $($signature.SignerCertificate.Subject)"
} elseif ($AllowUnsignedTrial -and $signature.Status -eq 'NotSigned' -and
          $file.Name -match '^NutriCoreTrial_\d+\.\d+\.\d+_x64-setup\.exe$') {
    Write-Warning 'Unsigned trial only'
} else {
    throw "Signature rejected ($($signature.Status))"
}
Write-Output "SHA256: $hash"

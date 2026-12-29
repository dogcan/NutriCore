$ErrorActionPreference = 'Stop'
if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:GITHUB_ACTIONS -ne 'true' -or
    !(Test-Path -LiteralPath '.\shared\.trial' -PathType Leaf)) {
    throw 'Disposable GitHub Windows runner required'
}
$env:PSModulePath = "$PSHOME\Modules"
$name = 'nc' + [guid]::NewGuid().ToString('N').Substring(0, 12)
$password = ConvertTo-SecureString ('T!8a' + [guid]::NewGuid().ToString('N')) -AsPlainText -Force
$user = New-LocalUser -Name $name -Password $password -AccountExpires (Get-Date).AddHours(1)
try {
    $sid = $user.SID.Value
    $users = [System.Security.Principal.SecurityIdentifier]'S-1-5-32-545'
    if ($sid -notin (Get-LocalGroupMember -SID $users).SID.Value) {
        Add-LocalGroupMember -SID $users -Member $user
    }
    icacls.exe . /grant:r "*${sid}:(RX)"
    if ($LASTEXITCODE) { throw 'Trial directory ACL failed' }
    icacls.exe .\shared /grant:r "*${sid}:(OI)(CI)RX"
    if ($LASTEXITCODE) { throw 'Read-only trial ACL failed' }
    icacls.exe .\destination /grant:r "*${sid}:(OI)(CI)M"
    if ($LASTEXITCODE) { throw 'Destination ACL failed' }
    $credential = [PSCredential]::new("$env:COMPUTERNAME\$name", $password)
    $shared = (Resolve-Path -LiteralPath .\shared).Path
    $process = Start-Process -FilePath "$shared\runtime\python.exe" -WorkingDirectory $shared `
        -ArgumentList '-I -B worker.py receive' -Credential $credential -LoadUserProfile `
        -WindowStyle Hidden -PassThru -Wait
    if ($process.ExitCode -ne 0) { throw "Second profile failed ($($process.ExitCode))" }
} finally {
    Remove-LocalUser -SID $user.SID
    $password.Dispose()
}

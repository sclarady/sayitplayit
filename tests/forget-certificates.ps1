# Only for GitHub's throwaway test computers. Removes the certificates GitHub's sites depend on, as on a new Windows PC.
# Always run restore-certificates.ps1 afterwards: without them the test computer can't tell GitHub that it has finished.
if (-not $env:GITHUB_ACTIONS) { throw 'This changes Windows. It is only for the test computers at GitHub.' }
# GitHub changes its certificate company now and then, so this asks which one is in use instead of naming it here.
$find = @'
import _ssl, hashlib, socket, ssl
for site in ("github.com", "api.github.com"):
    try:
        with ssl.create_default_context().wrap_socket(socket.create_connection((site, 443), 20), server_hostname=site) as s:
            print(hashlib.sha1(s._sslobj.get_verified_chain()[-1].public_bytes(_ssl.ENCODING_DER)).hexdigest())
    except ssl.SSLCertVerificationError:
        pass
'@
$script = Join-Path $env:RUNNER_TEMP 'find-certificates.py'
Set-Content $script $find -Encoding ascii
$saved = Join-Path $env:RUNNER_TEMP 'saved-certificates'         # for restore-certificates.ps1
New-Item -ItemType Directory -Force $saved | Out-Null
$stores = 'LocalMachine\Root', 'LocalMachine\AuthRoot', 'LocalMachine\CA', 'CurrentUser\Root', 'CurrentUser\AuthRoot', 'CurrentUser\CA' | ForEach-Object { "Cert:\$_" }
for ($i = 0; $i -lt 10; $i++) {         # there can be more than one way to a trusted certificate
  $used = @(python $script)
  if ($LASTEXITCODE) { throw 'Could not look at the certificates' }
  if (-not $used) { break }
  Get-ChildItem $stores -ErrorAction SilentlyContinue | Where-Object Thumbprint -In $used |
    ForEach-Object {
      "Removing $($_.Subject)"
      [IO.File]::WriteAllBytes("$saved\$($_.Thumbprint).cer", $_.RawData)
      Remove-Item $_.PSPath -ErrorAction SilentlyContinue
    }
}

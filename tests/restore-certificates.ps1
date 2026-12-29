# Only for GitHub's throwaway test computers. Puts back what forget-certificates.ps1 removed.
if (-not $env:GITHUB_ACTIONS) { throw 'This changes Windows. It is only for the test computers at GitHub.' }
$store = [Security.Cryptography.X509Certificates.X509Store]::new('Root', 'LocalMachine')
$store.Open('ReadWrite')
Get-ChildItem (Join-Path $env:RUNNER_TEMP 'saved-certificates') -Filter *.cer -ErrorAction SilentlyContinue | ForEach-Object {
  $one = [Security.Cryptography.X509Certificates.X509Certificate2]::new($_.FullName)
  "Putting back $($one.Subject)"
  $store.Add($one)
}
$store.Close()

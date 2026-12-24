# Only for GitHub's throwaway test computers. Removes the certificates GitHub's sites depend on, as on a new Windows PC.
if (-not $env:GITHUB_ACTIONS) { throw 'This changes Windows. It is only for the test computers at GitHub.' }
$names = 'USERTrust ECC Certification Authority|USERTrust RSA Certification Authority|Sectigo Public Server Authentication Root'
Get-ChildItem Cert:\LocalMachine\Root, Cert:\LocalMachine\AuthRoot, Cert:\LocalMachine\CA, Cert:\CurrentUser\Root, Cert:\CurrentUser\CA |
  Where-Object Subject -Match $names | ForEach-Object { "Removing $($_.Subject)"; Remove-Item $_.PSPath -ErrorAction SilentlyContinue }

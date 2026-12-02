# test script for flask_app_login.py -- use in Virtualbox VM, not in Docker
# programm flask_app_login needs to be running

$BaseUrl = "http://127.0.0.1:5555"

Write-Host "Deleting all test records"
curl.exe -k -X DELETE "$BaseUrl/delete/all"

$InsecureUser = "ABCDEFG"
$InsecurePw   = "123456789"
$SecureUser   = "RMNOPQR"
$SecurePw     = "123456789"

Write-Host "Creating new user v1 insecure"
curl.exe -k -X POST -F "username=$InsecureUser" -F "password=$InsecurePw" "$BaseUrl/signup/v1"

Write-Host "Testing login v1"
curl.exe -k -X POST -F "username=$InsecureUser" -F "password=$InsecurePw" "$BaseUrl/login/v1"

# Replace fixed username with variable SecureUser and variable password SecurePw
Write-Host "Creating new user v2 secure"
curl.exe -k -X POST -F "username=$SecureUser" -F "password=$SecurePw" "$BaseUrl/signup/v2"

Write-Host "Testing login v2"
curl.exe -k -X POST -F "username=$SecureUser" -F "password=$SecurePw" "$BaseUrl/login/v2"
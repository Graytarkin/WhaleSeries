import requests

print("Hello, Docker Python Environment!")

# テストとしてGitHubのAPIからデータを取得
response = requests.get("https://github.com")
print(f"GitHub API Status Code: {response.status_code}")
import requests
import time

class Marzban:
    def __init__(self, host, user, password):
        self.host = host.rstrip('/')
        self.user = user
        self.password = password
        self.token = None
        self.token_expiry = 0

    def get_token(self):
        if self.token and time.time() < self.token_expiry:
            return self.token
        
        url = f"{self.host}/api/admin/token"
        data = {"username": self.user, "password": self.password}
        response = requests.post(url, data=data)
        
        if response.status_code == 200:
            result = response.json()
            self.token = result['access_token']
            self.token_expiry = time.time() + result['expires_in'] - 10
            return self.token
        return None

    def create_user(self, username, days):
        token = self.get_token()
        if not token: return None

        headers = {"Authorization": f"Bearer {token}"}
        import datetime
        expire_timestamp = int((datetime.datetime.now() + datetime.timedelta(days=days)).timestamp())

        payload = {
            "username": username,
            "proxies": {"vless": {}},
            "expire": expire_timestamp,
            "data_limit": 0
        }

        response = requests.post(f"{self.host}/api/user", headers=headers, json=payload)
        if response.status_code in [200, 201]:
            return response.json().get('subscription_url')
        return None

    def extend_user(self, username, days):
        token = self.get_token()
        if not token: return False

        headers = {"Authorization": f"Bearer {token}"}
        # 1. Get current user
        res = requests.get(f"{self.host}/api/user/{username}", headers=headers)
        if res.status_code != 200: return False
        
        user_data = res.json()
        current_expire = user_data.get('expire', 0)
        now = int(time.time())
        
        # Logic: if expired, start from now. If active, add to current.
        new_expire = (current_expire if current_expire > now else now) + (days * 86400)
        
        payload = {"expire": new_expire}
        res_modify = requests.put(f"{self.host}/api/user/{username}", headers=headers, json=payload)
        return res_modify.status_code == 200
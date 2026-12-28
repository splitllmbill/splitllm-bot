import os
import requests
import logging

logger = logging.getLogger(__name__)

class APIClient:
    def __init__(self):
        self.base_url = os.getenv("BACKEND_URL")
        self.secret = os.getenv("BOT_SERVICE_SECRET")
        if not self.base_url or not self.secret:
            raise ValueError("BACKEND_URL and BOT_SERVICE_SECRET must be set in .env")

    def _get_headers(self, telegram_id):
        return {
            "X-Bot-Secret": self.secret,
            "X-Telegram-User-ID": str(telegram_id),
            "Content-Type": "application/json"
        }

    def _handle_response(self, response):
        try:
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            logger.error(f"API Error: {e.response.status_code} - {e.response.text}")
            if e.response.status_code == 404:
                 return {"error": "User not linked or resource not found."}
            if e.response.status_code == 401 or e.response.status_code == 403:
                 return {"error": "Unauthorized. Please start the bot again or check linkage."}
            return {"error": f"Backend error: {e.response.text}"}
        except Exception as e:
            logger.error(f"Request failed: {e}")
            return {"error": "Failed to connect to backend."}

    def get_groups(self, telegram_id):
        url = f"{self.base_url}/api/bot/groups"
        response = requests.get(url, headers=self._get_headers(telegram_id), timeout=30)
        return self._handle_response(response)

    def get_friends(self, telegram_id):
        url = f"{self.base_url}/api/bot/friends"
        response = requests.get(url, headers=self._get_headers(telegram_id), timeout=30)
        return self._handle_response(response)

    def get_stats(self, telegram_id):
        url = f"{self.base_url}/api/bot/stats"
        response = requests.get(url, headers=self._get_headers(telegram_id), timeout=30)
        return self._handle_response(response)

    def get_dues(self, telegram_id, filter_by=None):
        url = f"{self.base_url}/api/bot/dues"
        params = {}
        if filter_by:
            params['filter'] = filter_by
        response = requests.get(url, headers=self._get_headers(telegram_id), params=params, timeout=30)
        return self._handle_response(response)

    def post_personal_expense(self, telegram_id, text):
        url = f"{self.base_url}/api/bot/expense/personal"
        data = {"text": text}
        response = requests.post(url, json=data, headers=self._get_headers(telegram_id), timeout=30)
        return self._handle_response(response)

    def post_group_expense(self, telegram_id, group_name, amount, description):
        url = f"{self.base_url}/api/bot/expense/group"
        data = {
            "group_name": group_name,
            "amount": amount,
            "description": description
        }
        response = requests.post(url, json=data, headers=self._get_headers(telegram_id), timeout=30)
        return self._handle_response(response)

    def post_receipt(self, telegram_id, image_file, group_id=None):
        url = f"{self.base_url}/api/bot/receipt"
        headers = self._get_headers(telegram_id)
        # requests will set content-type for multipart automatically, so we remove json content type
        del headers["Content-Type"] 
        
        files = {'file': image_file}
        data = {}
        if group_id:
            data['group_id'] = group_id
            
        response = requests.post(url, files=files, data=data, headers=headers, timeout=60)
        return self._handle_response(response)

    def check_linkage(self, telegram_id):
        """Simple ping to check if user exists/linked"""
        # We can use get_stats or a dedicated ping endpoint. Using groups for now as it's lightweight.
        res = self.get_groups(telegram_id)
        return "error" not in res

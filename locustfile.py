import random
import string
from locust import HttpUser, task, between

class ShortenerUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.token = None
        r = self.client.post(
            '/auth/register',
            json={
                'username': ''.join(random.choices(string.ascii_lowercase, k=8)),
                'password': 'pass1',
            },
        )
        if r.status_code == 200:
            self.token = r.json().get('access_token')
        self.short_codes = []

    @task(3)
    def create_link(self):
        url = f'https://example.com/{random.randint(1, 10000)}'
        r = self.client.post(
            '/links/shorten',
            json={'original_url': url},
            headers={'Authorization': f'Bearer {self.token}'} if self.token else {},
        )
        if r.status_code == 200:
            self.short_codes.append(r.json()['short_code'])

    @task(2)
    def get_redirect(self):
        if self.short_codes:
            code = random.choice(self.short_codes)
            self.client.get(f'/links/{code}', follow_redirects=False)

    @task(1)
    def get_stats(self):
        if self.short_codes:
            code = random.choice(self.short_codes)
            self.client.get(f'/links/{code}/stats')
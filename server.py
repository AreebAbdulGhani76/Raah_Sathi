"""The API as Vercel runs it. See "Deploy on Vercel" in README.md; locally, use uvicorn instead.

Vercel writes the visitor's address in X-Forwarded-For itself, over anything the visitor sent.
That makes the header safe to believe there, and only there.
"""

from raah_sathi.api import create_app

app = create_app(client_address_header="x-forwarded-for")

#!/usr/bin/env python
"""
Run the karaoke backend server
"""
from app import create_app

if __name__ == '__main__':
    app = create_app()
    # Bind to IPv6 wildcard so localhost (::1) and IPv4 (127.0.0.1) both work.
    app.run(debug=True, host='::', port=5001)

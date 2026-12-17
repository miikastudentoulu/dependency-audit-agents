import os
from datetime import datetime, timedelta

import jwt
from tzlocal import get_localzone


def make_token(user):
    expires = datetime.now(get_localzone()) + timedelta(hours=8)
    return jwt.encode({"user": user, "exp": expires}, os.environ["TOKEN_KEY"], algorithm="HS256").decode("utf-8")


def read_token(token):
    return jwt.decode(token, os.environ["TOKEN_KEY"])["user"]

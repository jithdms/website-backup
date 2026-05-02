import bcrypt

password = '1234'
hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
print(hashed.decode())

import base64
payload = 'a/../../flag'
print(base64.b64encode(payload.encode()).decode())
# 결과: YS8uLi8uLi9mbGFn

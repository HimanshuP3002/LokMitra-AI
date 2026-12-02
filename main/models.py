from pymongo import MongoClient
from datetime import datetime, timezone
from django.contrib.auth.hashers import check_password, make_password
from pymongo import ReturnDocument

class LokMitra_Users:
    def register(self, fname, email, phone, pwd, password_is_hashed=False):
        stat = {}
        try:
            client = MongoClient("mongodb://localhost:27017/")
            db = client['LokMitra_Users']
            coll = db['Users']

            # A repeated OTP verification must return the original account and
            # serial instead of allocating a new one.
            existing_user = coll.find_one({'Email': email})
            if existing_user:
                stat['msg'] = "Registration Successful"
                stat['serial_number'] = existing_user.get('SerialNumber')
                return stat

            counter = db['Counters'].find_one_and_update(
                {'_id': 'LokMitraAI'},
                {'$inc': {'sequence': 1}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            serial_number = f"LM-{counter['sequence']:06d}"

            dic = {}
            dic['SerialNumber'] = serial_number
            dic['FullName'] = fname
            dic['Email'] = email
            dic['MobileNumber'] = phone
            dic['Password'] = pwd if password_is_hashed else make_password(pwd)
            dic['CreatedAt'] = datetime.now(timezone.utc)

            try:
                coll.insert_one(dic)
            except Exception:
                # Handle concurrent submits for the same email without making
                # a second user record.
                existing_user = coll.find_one({'Email': email})
                if existing_user:
                    stat['msg'] = "Registration Successful"
                    stat['serial_number'] = existing_user.get('SerialNumber')
                    return stat
                raise

            stat['msg'] = "Registration Successful"
            stat['serial_number'] = serial_number

        except Exception as err:
            stat['err'] = 'Oops! Something went Wrong........!'
            print("Registration Models Error: " + str(err))

        return stat

    def login(self, email, pwd):
        stat = {
            'msg': None,
            'err': None
        }
        try:
            client = MongoClient("mongodb://localhost:27017/")
            db = client['LokMitra_Users']
            coll = db['Users']

            # Passwords are hashed in MongoDB, so first find by email and then
            # compare the submitted password with Django's password hash.
            existing_user = coll.find_one({"Email": email})

            if existing_user and check_password(
                pwd, existing_user.get("Password", "")
            ):
                stat["msg"] = "Login Successful"
                stat["user"] = {
                    "SerialNumber": existing_user.get("SerialNumber"),
                    "FullName": existing_user.get("FullName"),
                    "Email": existing_user.get("Email"),
                    "MobileNumber": existing_user.get("MobileNumber"),
                }
            else:
                stat["err"] = "Invalid email or password."

        except Exception as e:
            stat["err"] = "Unable to log in. Please try again."
            print("Login Models Error: " + str(e))

        return stat

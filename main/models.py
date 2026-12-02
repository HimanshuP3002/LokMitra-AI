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
            dic['Role'] = 'user'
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

    def get_user_role(self, email):
        """Return the stored role for an email; older accounts default to user."""
        client = MongoClient("mongodb://localhost:27017/")
        db = client['LokMitra_Users']
        user = db['Users'].find_one(
            {'Email': email.strip().lower()},
            {'_id': 0, 'Role': 1},
        )
        return user.get('Role', 'user') if user else None

    def list_users(self, manager_emails=()):
        """Return safe user-list fields only; never expose password hashes."""
        client = MongoClient("mongodb://localhost:27017/")
        db = client['LokMitra_Users']
        users = list(
            db['Users'].find(
                {},
                {
                    '_id': 0,
                    'SerialNumber': 1,
                    'FullName': 1,
                    'Email': 1,
                    'MobileNumber': 1,
                    'CreatedAt': 1,
                    'Role': 1,
                },
            ).sort('CreatedAt', -1)
        )

        manager_emails = {email.casefold() for email in manager_emails}
        for user in users:
            email = user.get('Email', '')
            stored_role = user.get('Role', 'user')
            user['Role'] = (
                'admin'
                if stored_role == 'admin' or email.casefold() in manager_emails
                else 'user'
            )
        return users

    def update_user_role(self, email, role):
        """Update a registered user's role to the supported role values."""
        if role not in {'admin', 'user'}:
            return False

        client = MongoClient("mongodb://localhost:27017/")
        db = client['LokMitra_Users']
        result = db['Users'].update_one(
            {'Email': email.strip().lower()},
            {'$set': {'Role': role}},
        )
        return result.matched_count == 1

    def count_admins(self):
        """Count accounts explicitly stored with the administrator role."""
        client = MongoClient("mongodb://localhost:27017/")
        db = client['LokMitra_Users']
        return db['Users'].count_documents({'Role': 'admin'})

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

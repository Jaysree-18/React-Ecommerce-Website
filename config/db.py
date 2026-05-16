import os
import json
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError
from dotenv import load_dotenv

# Load .env variables
load_dotenv()

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')

# ---------------- MOCK DATABASE (JSON FALLBACK) ---------------- #

class MockCollection:
    def __init__(self, name):
        self.name = name
        self.file_path = f'{name}.json'

        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w') as f:
                json.dump([], f)

    def _read(self):
        try:
            with open(self.file_path, 'r') as f:
                return json.load(f)
        except:
            return []

    def _write(self, data):
        with open(self.file_path, 'w') as f:
            json.dump(data, f, indent=4)

    def find_one(self, query=None, sort=None):
        data = self._read()

        if not query:
            return data[0] if data else None

        for item in data:
            if all(str(item.get(k)) == str(v) for k, v in query.items()):
                return item
        return None

    def find(self, query=None):
        class MockCursor:
            def __init__(self, items):
                self.items = items

            def sort(self, key, direction):
                return self.items[::-1] if direction == -1 else self.items

            def __iter__(self):
                return iter(self.items)

        data = self._read()

        if not query:
            return MockCursor(data)

        result = [
            item for item in data
            if all(str(item.get(k)) == str(v) for k, v in query.items())
        ]

        return MockCursor(result)

    def insert_one(self, doc):
        from bson.objectid import ObjectId

        data = self._read()

        doc['_id'] = str(ObjectId())
        data.append(doc)

        self._write(data)

        class Result:
            def __init__(self, _id):
                self.inserted_id = _id

        return Result(doc['_id'])

    def update_one(self, query, update):
        data = self._read()

        for i, item in enumerate(data):
            if all(str(item.get(k)) == str(v) for k, v in query.items()):

                if '$set' in update:
                    data[i].update(update['$set'])

                if '$inc' in update:
                    for k, v in update['$inc'].items():
                        data[i][k] = data[i].get(k, 0) + v

                self._write(data)
                return

# ---------------- REAL MONGODB CONNECTION ---------------- #

try:
    print("[*] Connecting to MongoDB...")

    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    client.server_info()   # connection test

    db = client['hackerrank_clone']

    users_collection = db['users']
    questions_collection = db['questions']
    submissions_collection = db['submissions']
    assessments_collection = db['assessments']
    test_cases_collection = db['test_cases']

    print("[+] MongoDB Connected Successfully!")

except ServerSelectionTimeoutError:
    print("[-] MongoDB not found. Switching to JSON database...")

    users_collection = MockCollection('users')
    questions_collection = MockCollection('questions')
    submissions_collection = MockCollection('submissions')
    assessments_collection = MockCollection('assessments')
    test_cases_collection = MockCollection('test_cases')
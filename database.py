from pymongo import MongoClient
import gridfs

MONGO_URL = "mongodb://localhost:27017"
client = MongoClient(MONGO_URL)

db = client["school_db"]
students_collection = db["students"]
fs = gridfs.GridFS(db)

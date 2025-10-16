from pymongo import MongoClient

uri = "mongodb+srv://brockholc_db_user:3Hx8T57w2HIMcQXk@cluster0.jev9tbj.mongodb.net/?retryWrites=true&w=majority"
client = MongoClient(uri)

try:
    client.admin.command('ping')
    print("Pinged your deployment. You successfully connected to MongoDB!")
except Exception as e:
    print(e)

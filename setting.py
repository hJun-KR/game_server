import os
import dotenv
dotenv.load_dotenv()

TOKEN = str(os.getenv("TOKEN"))
MONGODB = str(os.getenv("MONGODB"))
import sys
sys.path.insert(0, 'c:/Users/20916/PycharmProjects/Knowledge_Graph2')
from dotenv import load_dotenv
load_dotenv('c:/Users/20916/PycharmProjects/Knowledge_Graph2/.env')
from src.ai.deepseek_client import DeepSeekClient
c = DeepSeekClient()
print('available:', c.available)
print('model:', c.model)
if c.available:
    reply = c.ask('Hello, please introduce yourself in one sentence.')
    print('AI reply:', reply)
else:
    print('NOT enabled - check DEEPSEEK_API_KEY in .env')


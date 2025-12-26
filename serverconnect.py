from dotenv import load_dotenv
from anthropic import Anthropic
import json
from mcp.client.stdio import stdio_client
from typing import List,Dict,TypedDict
from mcp import ClientSession,StdioServerParameters, types
from contextlib import AsyncExitStack
import asyncio


load_dotenv()

class ToolDefinition(TypedDict):
    name:str
    description:str
    input_schema:dict



class MCP_Bot:
    def __init__(self):
        self.sessions:List[ClientSession]=[]
        self.exit_stack=AsyncExitStack()
        self.client=Anthropic()
        self.available_tools:List[ToolDefinition]=[]
        self.tool_to_session:Dict[str,ClientSession]={}
    

    async def connect_to_server(self,server_name:str,server_config:dict)->None:
        try:
            server_params=StdioServerParameters(**server_config)
            stdio_transport=await self.exit_stack.enter_async_context(stdio_client(server_params))
            read,write=stdio_transport
            session=await self.exit_stack.enter_async_context(ClientSession(read,write))
            await session.initialize()
            response=await session.list_tools()
            tools=response.tools
            for tool in tools:
                self.tool_to_session[tool.name]=session
                self.available_tools.append({
                    "name":tool.name,
                    "description":tool.description,
                    "input_schema":tool.input_schema
                })
        except Exception as e:
            print(f"Error connecting to server {server_name}: {e}")
    
    async def connect_to_servers(self)->None:
        try:
            with open("server_config.json","r") as f:
                data=json.load(f)
            servers=data.get("mcpServers",{})
            for serverName,serverConfig in servers.items():
                await self.connect_to_server(serverName,serverConfig)
        except Exception as e:
            print(f"Error loading server configuration: {e}")
    

    async def process_query(self,query:str)->str:
        message={
            "role":"user",
            "content":query
        }
        response=await self.client.messages.create(model='claude-3-7-sonnet-20250219',max_tokens=3000,messages=[message],tools=self.available_tools)
        processing=True
        while processing:
            assistant_content=[]
            for content in response.content:
                if content.type=="text":
                    assistant_content.append(content.text)
                elif content.type=="tool_call":
                    tool_name=content.tool_name
                    tool_input=content.tool_input
                    session=self.tool_to_session.get(tool_name)
                    if session:
                        tool_response=await session.call_tool(tool_name,tool_input)
                        response=await self.client.messages.create(model='claude-3-7-sonnet-20250219',max_tokens=3000,messages=[
                            {
                                "role":"user",
                                "content":query
                            },
                            {
                                "role":"assistant",
                                "content":{
                                    "type":"tool_response",
                                    "tool_name":tool_name,
                                    "tool_response":tool_response.result
                                }
                            }
                        ],tools=self.available_tools)
                        break
                else:
                    assistant_content.append("[Unsupported content type]")

    async def chatloop(self):
        while True:
            query=input("You: ")
            if query.lower() in ["exit","quit"]:
                print("Exiting chat.")
                break
            response=await self.process_query(query)
            print(f"Bot: {response}")

async def main():
    bot=MCP_Bot()
    await bot.connect_to_servers()
    await bot.chatloop()

if __name__=="__main__":
    asyncio.run(main())
        
        

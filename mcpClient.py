from fastmcp import FastMCPClient
import json
from dotenv import load_dotenv
import os
from mcp.client.stdio import stdio_client
from mcp import ClientSession,StdioServerParameters,types
from contextlib import AsyncExitStack
from anthropic import Anthropic
from typing import List,Dict,TypedDict
import asyncio

load_dotenv()

#import all necessary files ->  load env -> Create a tool definition class -> Create MCPClient class with sessions, claude client,available tools, tools to session
# -> create a connect to server function (serverparams, stdio transport setup,Client Session to read and write, initialize session, list tools, map tools to sessions, add to available tools)
# -> connect to multiple servers (open server config file, iterate through servers, call connect to server function, handle exceptions)
# -> process query function to send the read and write tool responses back and forth between the user and the tool
# -> chat loop to continuously take user input until exit command

class ToolDefinition(TypedDict):
    name:str
    description:str
    input_schema:Dict[str,any]


class MCPClient:
    def __init__(self):
        self.sessions:List[ClientSession]=[]
        self.exit_stack=AsyncExitStack()
        self.client=Anthropic()
        self.available_tools:List[ToolDefinition]=[]
        self.tools_to_session:Dict[str,ClientSession]={}

    async def connect_to_server(self,server_name:str,server_config:dict)-> None:
        #Take the server parameters
        #create stdio transport client
        server_params=StdioServerParameters(**server_config)
        stdio_transport=await self.exit_stack.enter_async_context(stdio_client(server_params))
        read,write=stdio_transport
        session=await self.exit_stack.enter_async_context(ClientSession(read,write))
        await session.initialize()
        self.sessions.append(session)
        response=await session.list_tools()
        tools=response.tools
        for tool in tools:
            self.tools_to_session[tool.name]=session
            self.available_tools.append({
                "name":tool.name,
                "description":tool.description,
                "input_schema":tool.input_schema
            })

    
    async def connect_to_servers(self)-> None:
        try:
            with open("server_config.json","r") as f:
                data=json.load(f)
            servers=data.get("mcpServers",[])
            for serverName,serverConfig in servers.items():
                try:
                    await self.connect_to_server(serverName,serverConfig)
                except Exception as e:
                    print(f"Error connecting to {serverName}: {e}")
                    continue
        except Exception as e:
            print(f"Error loading server configuration: {e}")
            return
    
    async def process_query(self,query:str)-> str:
        messages=[{
            "role":"user",
            "content":query
        }]
        response=await self.client.messages.create(model='claude-3-7-sonnet-20250219',max_tokens=3000,messages=messages,tools=self.available_tools)
        process_query=True
        while process_query:
            assistant_content=[]
            for content in response.content:
                if content.type=="text":
                    assistant_content.append(content.text)
                elif content.type=="tool_use":
                    assistant_content.append(content)
                    tool_name=content.tool_use.name
                    tool_id=content.tool_use.id
                    tool_args=content.tool_use.input
                    messages.append({'role':'assistant', 'content':assistant_content})
                    session=self.tools_to_session.get(tool_name)
                    if session:
                        result=await session.call_tool(tool_name,arguments=tool_args)
                        messages.append({
                            "role":"user",
                            "content":[
                                {
                                    "type":"tool_result",
                                    "tool_use_id":tool_id,
                                    "content":result
                                }
                            ]
                        })
                        response=await self.client.messages.create(
                            max_tokens=3000,
                            messages=messages,
                            tools=self.available_tools
                        )
                        if len(response.content>1) and response.content[0].type=="text":
                            print(response.content[0].text)
                            process_query=False

        
    async def chat_loop(self):
        while True:
            query=input("Enter your query: ")
            if query.lower()=="exit":
                break
            else:
                result=await self.process_query(query)
                print(result)
        


async def main():
    chatbot=MCPClient()
    await chatbot.connect_to_servers()
    await chatbot.chat_loop()
    await chatbot.exit_stack.aclose()
    print("Exiting...")

if __name__=="__main__":
    asyncio.run(main())








import arxiv
import os
import dotenv
import anthropic
import json
from dotenv import load_dotenv
from typing import List

PAPER_DIR="papers"


def search_paper(query:str,max_results:int=10)->List[str]:
    client=arxiv.Client()
    max_results=min(max_results,20)
    search=arxiv.Search(query=query,max_results=max_results,sort_by=arxiv.SortCriterion.Relevance)
    papers=client.results(search)

    path=os.path.join(PAPER_DIR,query.lower().replace(" ","_"))
    os.makedirs(path,exists_ok=True)
    file_path=os.path.join(path,"papers_info.json")
    try:
        with open(file_path,"r") as f:
            papers_info=json.load(f)
    except FileNotFoundError:
        papers_info=[]
    papers_info=[]
    for paper in papers:
        paper_info={
            'title':paper.title,
            'author':paper.authors,
            'summary':paper.summary,
            'url':paper.entry_id,
            'published':paper.published,
            'updated':paper.updated,
            'categories':paper.categories,
            'abstract':paper.abstract,
            'pdf_url':paper.pdf_url,
            'download_url':paper.download_url,
            'download_pdf':paper.download_pdf,
            'download_epub':paper.download_epub,
        }
        papers_info.append(paper_info)
    with open(file_path,"w") as f:
        json.dump(papers_info,f,indent=4)
    return papers_info


def extract_paper_info(paper_id:str)->str:
    for item in os.dir(PAPER_DIR):
        item_path=os.path.join(PAPER_DIR,item)
        if os.path.isdir(item_path):
            file_path=os.path.join(item_path,"papers_info.json")
            if os.path.exists(file_path):
                with open(file_path,"r") as f:
                    papers_info=json.load(f)
                    if paper_id in papers_info:
                        return json.dumps(papers_info[paper_id],indent=4)
                    else:
                        return "Paper not found"
            else:
                return None


tools=[
    {
        "name":"search_paper",
        "description":"Search for a paper",
        "input_schema":{
            "type":"object",
            "properties":{
                "query":{
                    "type":"string",
                    "description":"The query to search for"
                },
                "max_results":{
                    "type":"integer",
                    "description":"The maximum number of results to return"
                }
            },
            "required":["query"]
        }
    },
    {
        "name":"extract_paper_info",
        "description":"Extract information about a paper",
        "input_schema":{
            "type":"object",
            "properties":{
                "paper_id":{
                    "type":"string",
                    "description":"The ID of the paper to extract information about"
                }
            },
            "required":["paper_id"]
        }
    }
]

#Tool mapping 
mapping={
    "search_paper":search_paper,
    "extract_paper_info":extract_paper_info,
}

def execute_tool(tool_name,tool_args):
    result=mapping[tool_name](**tool_args)
    if result is None:
        result="The operation did not succeed"
    elif isinstance(result,list):
        result=' '.join(result)
    elif isinstance(result,dict):
        result=json.dumps(result,indent=4)
    else:
        result=str(result)
    return result

load_dotenv()
client=Anthropic()

def process_query(query:str):
    messages=[{
        "role":"user",
        "content":query
    }]
    response=client.messages.create(max_tokens=1000,messages=messages,tools=tools,model="claude-3-5-sonnet-20241022")
    process_query=True
    while process_query:
        assistant_content=[]
        for content in response.content:
            if content.type=="text":
                assistant_content.append(content.text)
            elif content.type=="tool_use":
                tool_name=content.tool_use.name
                tool_args=content.tool_use.input
                tool_id=content.tool_use.id
                tool_result=execute_tool(tool_name,tool_args)
                messages.append({
                    "role":"user",
                    "content":{
                        "type":"tool_result",
                        "tool_use_id":tool_id,
                        "content":tool_result
                    }
                })
            response=client.messages.create(max_tokens=1000,model="claude-3-5-sonnet-20241022",messages=messages)
            if len(response.content)==1 and response.content[0].type=="text":
                process_query=False
                print(response.content[0].text)
                return response.content[0].text


def chat_loop():
    print("Type your query or 'exit' to quit")
    while True:
        try:
            input("Enter your query")
            if query.lower()=="exit":
                break
            else:
                result=process_query(query)
                print(result)
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"An error occurred: {e}")
            continue

if __name__=="__main__":
    chat_loop()
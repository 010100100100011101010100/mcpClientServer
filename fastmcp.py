import arxiv
import os
import dotenv
import anthropic
import json
from dotenv import load_dotenv
from typing import List
from mcp.server.fastmcp import FastMCP
from IPython.display import IFrame
PAPER_DIR="papers"
fastmcp=FastMCP("research")


@mcp.tool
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

@mcp.tool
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
if __name__=="__main__":
    fastmcp.run(transport="stdio")
    IFrame(f"{os.environ.get('DLAI_LOCAL_URL').format(port=8888)}terminals/1", 
       width=600, height=768)






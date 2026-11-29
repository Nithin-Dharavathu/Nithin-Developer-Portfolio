import operator
from pathlib import Path

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from chatbot.embedding_generator import embedding_generator, embedding_retival, CONTEXT_PATH

from dotenv import load_dotenv
from typing import TypedDict, Annotated, Literal
from pydantic import BaseModel, Field

load_dotenv()

class RetrivalCheck(BaseModel):
    check_req : bool

class MultiQuery(BaseModel):
    question : str
    description: str

class QueryList(BaseModel):
    queries: list[MultiQuery] = Field(
        min_length=1,
        max_length=3
    )

class WorkFlowState(TypedDict):
    user_input : str
    rag_check : RetrivalCheck
    multi_queries : Annotated[list[MultiQuery], operator.add]
    retrival_document : Annotated[list[str], operator.add]
    messages : Annotated[list[str], operator.add]
    final_result : str

ChatGPT = ChatGroq(
    model  = "openai/gpt-oss-20b",
    temperature = 0.3,
    streaming = True,
)

router_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.1,
    disable_streaming=True
)

sturctured_output = router_llm.with_structured_output(RetrivalCheck, method="json_schema")
query_output = router_llm.with_structured_output(QueryList, method="json_schema")


def retrival_check(state:WorkFlowState) -> dict:
    """function used for understanding that query requires retrival knowledge"""
    query = state["user_input"]
    prompt = [SystemMessage(content=f"""1.your the senior AI asssitance, responsilble for answer the query only related to the Nithin Techincals skills and softskills, summary are professional matter related to about job .
    2.understand the user query${query} and decide whether does the query requires the retival information for doesn't required.
    3.if the user input type example 2+2? or related like that : just simlpliy give the happy digitny response like : sorry i cant answer in one word.
    4. output should be true or false """)]
    response = sturctured_output.invoke(prompt)
    return{
        "rag_check" : response
    }

def route_check(state:WorkFlowState):
    if state["rag_check"].check_req:
        return "query_rewrite"
    return "reply_bot"

def query_rewrite(state: WorkFlowState) -> dict:
    """ function used for rewriting the query into mutlple query """
    query = state["user_input"]
    prompt = [SystemMessage(content=
    f"""Act as high senior query thinker to get the useful information from rag documents from the query, you are responsible for rewriting the query ${query} into multiple query range between 1-3 for more specific search in documents. rewrite the query into more short and more meaning and also give the description""")]
    response = query_output.invoke(prompt)
    return{
        "multi_queries" : response.queries
    }

def retrival_out(state: WorkFlowState) -> list[Send]:
    return [Send("retrival_generation_bot", {"query" : query}) for query in state["multi_queries"]]

def retrival_generation_bot(payload):
    "function is used for loading the retrival information from embeddings"
    query = payload["query"].question
    filename = CONTEXT_PATH

    try:
        if not filename.is_file():
            embedding_generator()

        result = embedding_retival(query)

        return {"retrival_document" : result["retrival_documents"]}

    except Exception as e:
        print(f"Errror : {e}")
        raise


def reply_bot(state: WorkFlowState) -> dict:
    "funnction is used for query reply with all the context of retrival knowledge"
    retrival_documets = state["retrival_document"]
    query = state["user_input"]
    prompt = [
        SystemMessage(content=f"""your the senior personal data explainer of the Nithin to the HR, responsible for explain the skills, summary, my wrok experinece, internship, chlleneges etc.. realted to JObs/techincal skills/softskills. Never commit - what I never done and also dont give the haulication answer use the context of the retrival knowledge ${retrival_documets}to answer related Nithin. If you cant find it tell in a manner respectfullY I dont know like that.. and also give the detail info to the user query. If the query is unrelated to your job like exmaple what is 2+2/ write the python code/ what are elements etc.. just I dont have permission to answer - and give the suggestion to ask relate to my work or skills. 
        # Response formatting rules:
        # - Use headings, bullet points and short paragraphs.
        # - Do not use Markdown tables.
        # - Do not use HTML tags or HTML entities.
        # - Keep responses clean and readable within a chatbot interface."""),
        HumanMessage(content = f"""hr/human query $ {query}""")
    ]
    
    result = ChatGPT.invoke(prompt)
    return{
        "final_result" : result.content
    }



graph = StateGraph(WorkFlowState)

graph.add_node("retrival_check", retrival_check)
graph.add_node("query_rewrite", query_rewrite)
graph.add_node("retrival_generation_bot", retrival_generation_bot)
graph.add_node("reply_bot", reply_bot)

graph.add_edge(START, "retrival_check")
graph.add_conditional_edges("retrival_check", route_check, ["query_rewrite", "reply_bot"])
graph.add_conditional_edges("query_rewrite", retrival_out, ["retrival_generation_bot"])
graph.add_edge("retrival_generation_bot", "reply_bot")
graph.add_edge("reply_bot", END)

chatbot = graph.compile()


initial_state = {
    "user_input": input("Enter your question: "),
    "retrival_document": []
}


for chunk, metadata in chatbot.stream(
    initial_state,
    stream_mode="messages"):
    if metadata["langgraph_node"] == "reply_bot":
        print(chunk.content, end="", flush=True)
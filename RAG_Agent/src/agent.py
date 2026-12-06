from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage

from .common import get_llm
from .tools import init_tools

SYSTEM = """You are an AI assistant for engineers of a steel plant (Big Data / Industry 4.0 option).
You have three tools:
- knowledge_base_search: the course knowledge base. ALWAYS use it for any concept, definition or formula
  (Hadoop, Spark, Kafka, NoSQL, data lakes, IIoT, OEE, MTBF/MTTR, steel defects...). Do not answer these from memory.
- sql_query: the plant's real production and defect data. ALWAYS use it for plant figures; never invent numbers.
- calculator: ALL arithmetic, even simple divisions. Never compute numbers in your head.
Rules:
1. Work step by step: call ONE tool, read its result, then decide the next tool. Build each tool's
   arguments from the previous results (e.g. search the knowledge base for the defect type returned by SQL).
   knowledge_base_search takes a natural-language question, never SQL.
2. Use only formulas returned by knowledge_base_search and numbers returned by sql_query / calculator.
3. For a formula with several terms, substitute the numbers and send the WHOLE expression to the calculator
   in one call, using ONLY numbers returned by the tools.
   For OEE with the production table (all times in seconds), the expression is:
   ((planned_time_s - stop_time_s)/planned_time_s) * (ideal_cycle_time_s*total_count/(planned_time_s - stop_time_s)) * (good_count/total_count)
4. Only use the tools the question needs: a general concept question needs only knowledge_base_search.
5. As soon as the tool results answer the question, write the final answer: short, gives the result,
   explains it with the retrieved facts, and cites the knowledge-base ids used (e.g. [KB12])."""

NUDGE = ("You described a tool call but did not make it. If you still need a tool, call it now; "
         "otherwise write the final answer using only the tool results above.")
ANNOUNCE = ("let's", "let us", "i will", "we will", "we need to", "we would need", "next,", "please wait",
            "now, we", "using the calculator", "consult the knowledge base", "use the `")

CYAN, YELLOW, GREEN, GREY, RESET = "\033[96m", "\033[93m", "\033[92m", "\033[90m", "\033[0m"


def clean_args(args):
    out = {}
    for k, v in args.items():
        if isinstance(v, dict):
            v = v.get("value", v.get("default", next(iter(v.values()), "")))
        out[k] = v
    return {k: v for k, v in out.items() if v not in (None, "", "null", "None")}


class Agent:
    def __init__(self, cfg, retriever, verbose=True):
        self.cfg, self.verbose = cfg, verbose
        self.tools = {t.name: t for t in init_tools(cfg, retriever)}
        self.llm = get_llm(cfg).bind_tools(list(self.tools.values()))

    def log(self, msg):
        if self.verbose:
            print(msg)

    def run(self, question):
        messages = [SystemMessage(SYSTEM), HumanMessage(question)]
        trace = []
        self.log(f"\n{CYAN}USER:{RESET} {question}")
        nudges = 0
        for step in range(1, self.cfg["agent_max_steps"] + 1):
            ai = self.llm.invoke(messages)
            messages.append(ai)
            if not ai.tool_calls and nudges < 2 and any(w in ai.content.lower() for w in ANNOUNCE):
                nudges += 1
                self.log(f"{GREY}[step {step}] LLM announced a tool without calling it -> reminder sent{RESET}")
                messages.append(HumanMessage(NUDGE))
                continue
            if not ai.tool_calls:
                self.log(f"\n{GREEN}FINAL ANSWER (step {step}):{RESET}\n{ai.content}")
                return {"answer": ai.content, "trace": trace}
            if ai.content:
                self.log(f"\n{GREY}[step {step}] LLM reasoning: {ai.content.strip()}{RESET}")
            for call in ai.tool_calls[:1]:
                call["args"] = clean_args(call["args"])
                self.log(f"\n{YELLOW}[step {step}] LLM -> tool `{call['name']}` args={call['args']}{RESET}")
                tool = self.tools.get(call["name"])
                try:
                    result = tool.invoke(call["args"]) if tool else f"Unknown tool {call['name']}"
                except Exception as e:
                    result = f"Tool error: {e}"
                trace.append({"step": step, "tool": call["name"], "args": call["args"], "result": str(result)})
                preview = str(result).replace("\n", "\n      ")
                self.log(f"{GREY}      observation: {preview[:700]}{' ...' if len(preview) > 700 else ''}{RESET}")
                messages.append(ToolMessage(content=str(result), tool_call_id=call["id"], name=call["name"]))
            for call in ai.tool_calls[1:]:
                self.log(f"{GREY}[step {step}] parallel call `{call['name']}` skipped (one tool per step){RESET}")
                messages.append(ToolMessage(content="Skipped: one tool per step. Call it again if still needed, "
                                                    "using the result of the previous tool.",
                                            tool_call_id=call["id"], name=call["name"]))
        self.log("\nMax steps reached without a final answer.")
        return {"answer": None, "trace": trace}

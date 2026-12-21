import json
import os
import sys

MODEL = "claude-sonnet-5-5"
MAX_STEPS = 10   # so it can't loop forever and burn money
# fake order data, stands in for a real database
orders = {
    "1001": {"status": "delivered", "total": 120, "days_since_delivery": 3},
    "1002": {"status": "delivered", "total": 80, "days_since_delivery": 45},
    "1003": {"status": "shipped", "total": 200, "days_since_delivery": None},
}


# ---- the tools (normal python functions) ----
def get_order(order_id):
    if order_id not in orders:
        return {"error": "order " + order_id + " not found"}
    return orders[order_id]


def calculate(a, b, op):
    if op == "add":
        return {"result": a + b}
    if op == "subtract":
        return {"result": a - b}
    if op == "multiply":
        return {"result": a * b}
    if op == "divide":
        if b == 0:
            return {"error": "cannot divide by zero"}
        return {"result": a / b}
    return {"error": "unknown op " + op}


# name -> function, so we can find the right one when claude asks for it
my_functions = {"get_order": get_order, "calculate": calculate}

# this is what claude actually sees. it never sees the python code above,
# only these descriptions, so they need to be clear
tools = [
    {
        "name": "get_order",
        "description": "Look up an order by its id. Gives status, total in USD and days since delivery. "
                       "Refunds are only allowed within 30 days of delivery.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "like '1001'"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "calculate",
        "description": "Do simple maths on two numbers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"},
                "op": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]},
            },
            "required": ["a", "b", "op"],
        },
    },
]


# ---- the agent loop ----
def run_agent(client, question):
    # the whole conversation lives in this list, we send all of it every time
    messages = [{"role": "user", "content": question}]

    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(
            model=MODEL, max_tokens=1024, tools=tools, messages=messages
        )

        # keep claude's reply in the history
        messages.append({"role": "assistant", "content": response.content})

        # no tool wanted -> this is the final answer
        if response.stop_reason != "tool_use":
            answer = ""
            for block in response.content:
                if block.type == "text":
                    answer = answer + block.text
            return answer

        # claude wants tools. run each one and collect the results
        results = []
        for block in response.content:
            if block.type == "tool_use":
                print("step", step, "- calling", block.name, block.input)
                try:
                    output = my_functions[block.name](**block.input)
                except Exception as e:
                    output = {"error": str(e)}   # tell claude what went wrong
                print("         got", output)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(output),
                })

        # send the results back as a user message, then loop again
        messages.append({"role": "user", "content": results})

    return "gave up, too many steps"


# ---- fake claude, so we can test without an api key ----
class Block:
    def __init__(self, **stuff):
        self.__dict__.update(stuff)


class FakeClient:
    def __init__(self):
        # replies are scripted, in order
        self.replies = [
            Block(stop_reason="tool_use", content=[
                Block(type="tool_use", id="t1", name="get_order", input={"order_id": "1002"})]),
            Block(stop_reason="tool_use", content=[
                Block(type="tool_use", id="t2", name="calculate", input={"a": 45, "b": 30, "op": "subtract"})]),
            Block(stop_reason="end_turn", content=[
                Block(type="text", text="Order 1002 was delivered 45 days ago. The limit is 30 days, "
                                        "so it is 15 days too late and not refundable.")]),
        ]
        self.messages = self   # so client.messages.create(...) works

    def create(self, **kwargs):
        return self.replies.pop(0)


# ---- start here ----
if __name__ == "__main__":
    if "--fake" in sys.argv:
        client = FakeClient()
        question = "Is order 1002 refundable?"
    else:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            sys.exit("no ANTHROPIC_API_KEY set. use --fake to test without one")
        import anthropic
        client = anthropic.Anthropic()
        question = " ".join(sys.argv[1:]) or "Is order 1002 refundable?"

    print("Q:", question)
    print("A:", run_agent(client, question))

import argparse
import os
import sys

import re

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=[{"role": "user", "content": args.p}],
        tools=
        [{"type": "function", 
            "function": {
                "name": "Read",
                "description": "Read and return the contents of a file",
                "parameters": { 
                    "type": "object",
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path to the file to read"
                        }
                    },
                    "required": ["file_path"]
                }
            }
        }],
    )

    if not chat.choices or len(chat.choices) == 0:
        raise RuntimeError("no choices in response")

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    messages=[{"role": "user", "content": args.p}]

    while True:
        response = chat.choices[0].message
        messages.append(response)

        if response.tool_calls is None:
            print(response.content)
            break

        for tool_call in response.tool_calls:
            result = execute_tool(tool_call) # this just returns the file contents rn
            messages.append({"role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": result})
            
        


    # # Change output depending on tool call
    # if chat.choices[0].message.tool_calls is not None: # call tool
    #     if chat.choices[0].message.tool_calls[0].function.name == "Read":
    #         # Parse arguments
    #         argument1 = chat.choices[0].message.tool_calls[0].function.arguments
    #         filepath = re.findall(r'"(.*?)"', argument1)[1] # This shouldn't throw an error hopefully

    #         with open(filepath, "r") as file:
    #             content = file.read()
    #             print(content)
    # else:
    #     print(chat.choices[0].message.content)

def execute_tool(tool_call):
    if tool_call.function.name == "Read":
            # Parse arguments
            argument1 = tool_call.function.arguments
            filepath = re.findall(r'"(.*?)"', argument1)[1] # This shouldn't throw an error hopefully

            with open(filepath, "r") as file:
                content = file.read()
                return content

if __name__ == "__main__":
    main()

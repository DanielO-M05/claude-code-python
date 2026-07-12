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


    messages=[{"role": "user", "content": args.p}]

    while True:

        response = call_api(messages)

        if not response.choices or len(response.choices) == 0:
            raise RuntimeError("no choices in response")
        
        messages.append(response.choices[0].message) # append response or message?

        if response.choices[0].message.tool_calls is None:
            print(response.choices[0].message.content)
            break

        for tool_call in response.choices[0].message.tool_calls:
            result = execute_tool(tool_call) # this just returns the file contents rn
            messages.append({"role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": result})

def execute_tool(tool_call):
    if tool_call.function.name == "Read":
        # Parse arguments
        argument1 = tool_call.function.arguments 
        filepath = re.findall(r'"(.*?)"', argument1)[1] # Could check that len > 0 but whatever

        with open(filepath, "r") as file:
            content = file.read()
            return content
            
    elif tool_call.function.name == "Write":
        argument1 = tool_call.function.arguments
        filepath = re.findall(r'"(.*?)"', argument1)[1]

        index = find_nth(argument1, "\"", 7)
        content = argument1[index+1:-2]
        content = content.replace("\\", "")
        # content = re.findall(r'"(.*?)"', argument1)[3] # This is fucking up
        # input is "arg1": "val1", "arg2": "print("val2")"
        # Value should be from the 7th quote to the second-to last character

        with open(filepath, "w") as file:
            file.write(content)
            return content

def find_nth(text, char, n):
    index = -1
    for _ in range(n):
        # Start searching from the index right after the last found match
        index = text.find(char, index + 1)
        if index == -1:
            return -1  # Returns -1 if the nth instance doesn't exist
    return index  
            
def call_api(messages):

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    chat = client.chat.completions.create(
        model="anthropic/claude-haiku-4.5",
        messages=messages,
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
        },
        {"type": "function",
            "function": {
                "name": "Write",
                "description": "Write content to a file",
                "parameters": {
                    "type": "object",
                    "required": ["file_path", "content"],
                    "properties": {
                        "file_path": {
                        "type": "string",
                        "description": "The path of the file to write to"
                        },
                        "content": {
                        "type": "string",
                        "description": "The content to write to the file"
                        }
                    }
                }
            }
        }],
    )

    return chat


if __name__ == "__main__":
    main()

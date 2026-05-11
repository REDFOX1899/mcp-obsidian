from collections.abc import Sequence
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)
import json
import os
import re
from datetime import date, datetime
from . import obsidian

api_key = os.getenv("OBSIDIAN_API_KEY", "")
obsidian_host = os.getenv("OBSIDIAN_HOST", "127.0.0.1")

if api_key == "":
    raise ValueError(f"OBSIDIAN_API_KEY environment variable required. Working directory: {os.getcwd()}")

TOOL_LIST_FILES_IN_VAULT = "obsidian_list_files_in_vault"
TOOL_LIST_FILES_IN_DIR = "obsidian_list_files_in_dir"

class ToolHandler():
    def __init__(self, tool_name: str):
        self.name = tool_name

    def get_tool_description(self) -> Tool:
        raise NotImplementedError()

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        raise NotImplementedError()
    
class ListFilesInVaultToolHandler(ToolHandler):
    def __init__(self):
        super().__init__(TOOL_LIST_FILES_IN_VAULT)

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="Lists all files and directories in the root directory of your Obsidian vault.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            },
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)

        files = api.list_files_in_vault()

        return [
            TextContent(
                type="text",
                text=json.dumps(files, indent=2)
            )
        ]
    
class ListFilesInDirToolHandler(ToolHandler):
    def __init__(self):
        super().__init__(TOOL_LIST_FILES_IN_DIR)

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="Lists all files and directories that exist in a specific Obsidian directory.",
            inputSchema={
                "type": "object",
                "properties": {
                    "dirpath": {
                        "type": "string",
                        "description": "Path to list files from (relative to your vault root). Note that empty directories will not be returned."
                    },
                },
                "required": ["dirpath"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:

        if "dirpath" not in args:
            raise RuntimeError("dirpath argument missing in arguments")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)

        files = api.list_files_in_dir(args["dirpath"])

        return [
            TextContent(
                type="text",
                text=json.dumps(files, indent=2)
            )
        ]
    
class GetFileContentsToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_get_file_contents")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="Return the content of a single file in your vault.",
            inputSchema={
                "type": "object",
                "properties": {
                    "filepath": {
                        "type": "string",
                        "description": "Path to the relevant file (relative to your vault root).",
                        "format": "path"
                    },
                },
                "required": ["filepath"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "filepath" not in args:
            raise RuntimeError("filepath argument missing in arguments")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)

        content = api.get_file_contents(args["filepath"])

        return [
            TextContent(
                type="text",
                text=json.dumps(content, indent=2)
            )
        ]
    
class SearchToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_simple_search")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="""Simple search for documents matching a specified text query across all files in the vault. 
            Use this tool when you want to do a simple text search""",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Text to a simple search for in the vault."
                    },
                    "context_length": {
                        "type": "integer",
                        "description": "How much context to return around the matching string (default: 100)",
                        "default": 100
                    }
                },
                "required": ["query"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "query" not in args:
            raise RuntimeError("query argument missing in arguments")

        context_length = args.get("context_length", 100)
        
        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
        results = api.search(args["query"], context_length)
        
        formatted_results = []
        for result in results:
            formatted_matches = []
            for match in result.get('matches', []):
                context = match.get('context', '')
                match_pos = match.get('match', {})
                start = match_pos.get('start', 0)
                end = match_pos.get('end', 0)
                
                formatted_matches.append({
                    'context': context,
                    'match_position': {'start': start, 'end': end}
                })
                
            formatted_results.append({
                'filename': result.get('filename', ''),
                'score': result.get('score', 0),
                'matches': formatted_matches
            })

        return [
            TextContent(
                type="text",
                text=json.dumps(formatted_results, indent=2)
            )
        ]
    
class AppendContentToolHandler(ToolHandler):
   def __init__(self):
       super().__init__("obsidian_append_content")

   def get_tool_description(self):
       return Tool(
           name=self.name,
           description="Append content to a new or existing file in the vault.",
           inputSchema={
               "type": "object",
               "properties": {
                   "filepath": {
                       "type": "string",
                       "description": "Path to the file (relative to vault root)",
                       "format": "path"
                   },
                   "content": {
                       "type": "string",
                       "description": "Content to append to the file"
                   }
               },
               "required": ["filepath", "content"]
           }
       )

   def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
       if "filepath" not in args or "content" not in args:
           raise RuntimeError("filepath and content arguments required")

       api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
       api.append_content(args.get("filepath", ""), args["content"])

       return [
           TextContent(
               type="text",
               text=f"Successfully appended content to {args['filepath']}"
           )
       ]
   
class PatchContentToolHandler(ToolHandler):
   def __init__(self):
       super().__init__("obsidian_patch_content")

   def get_tool_description(self):
       return Tool(
           name=self.name,
           description="Insert content into an existing note relative to a heading, block reference, or frontmatter field.",
           inputSchema={
               "type": "object",
               "properties": {
                   "filepath": {
                       "type": "string",
                       "description": "Path to the file (relative to vault root)",
                       "format": "path"
                   },
                   "operation": {
                       "type": "string",
                       "description": "Operation to perform (append, prepend, or replace)",
                       "enum": ["append", "prepend", "replace"]
                   },
                   "target_type": {
                       "type": "string",
                       "description": "Type of target to patch",
                       "enum": ["heading", "block", "frontmatter"]
                   },
                   "target": {
                       "type": "string", 
                       "description": "Target identifier (heading path, block reference, or frontmatter field)"
                   },
                   "content": {
                       "type": "string",
                       "description": "Content to insert"
                   }
               },
               "required": ["filepath", "operation", "target_type", "target", "content"]
           }
       )

   def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
       if not all(k in args for k in ["filepath", "operation", "target_type", "target", "content"]):
           raise RuntimeError("filepath, operation, target_type, target and content arguments required")

       api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
       api.patch_content(
           args.get("filepath", ""),
           args.get("operation", ""),
           args.get("target_type", ""),
           args.get("target", ""),
           args.get("content", "")
       )

       return [
           TextContent(
               type="text",
               text=f"Successfully patched content in {args['filepath']}"
           )
       ]
       
class PutContentToolHandler(ToolHandler):
   def __init__(self):
       super().__init__("obsidian_put_content")

   def get_tool_description(self):
       return Tool(
           name=self.name,
           description="Create a new file in your vault or update the content of an existing one in your vault.",
           inputSchema={
               "type": "object",
               "properties": {
                   "filepath": {
                       "type": "string",
                       "description": "Path to the relevant file (relative to your vault root)",
                       "format": "path"
                   },
                   "content": {
                       "type": "string",
                       "description": "Content of the file you would like to upload"
                   }
               },
               "required": ["filepath", "content"]
           }
       )

   def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
       if "filepath" not in args or "content" not in args:
           raise RuntimeError("filepath and content arguments required")

       api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
       api.put_content(args.get("filepath", ""), args["content"])

       return [
           TextContent(
               type="text",
               text=f"Successfully uploaded content to {args['filepath']}"
           )
       ]
   

class DeleteFileToolHandler(ToolHandler):
   def __init__(self):
       super().__init__("obsidian_delete_file")

   def get_tool_description(self):
       return Tool(
           name=self.name,
           description="Delete a file or directory from the vault.",
           inputSchema={
               "type": "object",
               "properties": {
                   "filepath": {
                       "type": "string",
                       "description": "Path to the file or directory to delete (relative to vault root)",
                       "format": "path"
                   },
                   "confirm": {
                       "type": "boolean",
                       "description": "Confirmation to delete the file (must be true)",
                       "default": False
                   }
               },
               "required": ["filepath", "confirm"]
           }
       )

   def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
       if "filepath" not in args:
           raise RuntimeError("filepath argument missing in arguments")
       
       if not args.get("confirm", False):
           raise RuntimeError("confirm must be set to true to delete a file")

       api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
       api.delete_file(args["filepath"])

       return [
           TextContent(
               type="text",
               text=f"Successfully deleted {args['filepath']}"
           )
       ]
   
class ComplexSearchToolHandler(ToolHandler):
   def __init__(self):
       super().__init__("obsidian_complex_search")

   def get_tool_description(self):
       return Tool(
           name=self.name,
           description="""Complex search for documents using a JsonLogic query. 
           Supports standard JsonLogic operators plus 'glob' and 'regexp' for pattern matching. Results must be non-falsy.

           Use this tool when you want to do a complex search, e.g. for all documents with certain tags etc.
           ALWAYS follow query syntax in examples.

           Examples
            1. Match all markdown files
            {"glob": ["*.md", {"var": "path"}]}

            2. Match all markdown files with 1221 substring inside them
            {
              "and": [
                { "glob": ["*.md", {"var": "path"}] },
                { "regexp": [".*1221.*", {"var": "content"}] }
              ]
            }

            3. Match all markdown files in Work folder containing name Keaton
            {
              "and": [
                { "glob": ["*.md", {"var": "path"}] },
                { "regexp": [".*Work.*", {"var": "path"}] },
                { "regexp": ["Keaton", {"var": "content"}] }
              ]
            }
           """,
           inputSchema={
               "type": "object",
               "properties": {
                   "query": {
                       "type": "object",
                       "description": "JsonLogic query object. ALWAYS follow query syntax in examples. \
                            Example 1: {\"glob\": [\"*.md\", {\"var\": \"path\"}]} matches all markdown files \
                            Example 2: {\"and\": [{\"glob\": [\"*.md\", {\"var\": \"path\"}]}, {\"regexp\": [\".*1221.*\", {\"var\": \"content\"}]}]} matches all markdown files with 1221 substring inside them \
                            Example 3: {\"and\": [{\"glob\": [\"*.md\", {\"var\": \"path\"}]}, {\"regexp\": [\".*Work.*\", {\"var\": \"path\"}]}, {\"regexp\": [\"Keaton\", {\"var\": \"content\"}]}]} matches all markdown files in Work folder containing name Keaton \
                        "
                   }
               },
               "required": ["query"]
           }
       )

   def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
       if "query" not in args:
           raise RuntimeError("query argument missing in arguments")

       api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
       results = api.search_json(args.get("query", ""))

       return [
           TextContent(
               type="text",
               text=json.dumps(results, indent=2)
           )
       ]

class BatchGetFileContentsToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_batch_get_file_contents")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="Return the contents of multiple files in your vault, concatenated with headers.",
            inputSchema={
                "type": "object",
                "properties": {
                    "filepaths": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "description": "Path to a file (relative to your vault root)",
                            "format": "path"
                        },
                        "description": "List of file paths to read"
                    },
                },
                "required": ["filepaths"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "filepaths" not in args:
            raise RuntimeError("filepaths argument missing in arguments")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
        content = api.get_batch_file_contents(args["filepaths"])

        return [
            TextContent(
                type="text",
                text=content
            )
        ]

class PeriodicNotesToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_get_periodic_note")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="Get current periodic note for the specified period.",
            inputSchema={
                "type": "object",
                "properties": {
                    "period": {
                        "type": "string",
                        "description": "The period type (daily, weekly, monthly, quarterly, yearly)",
                        "enum": ["daily", "weekly", "monthly", "quarterly", "yearly"]
                    },
                    "type": {
                        "type": "string",
                        "description": "The type of data to get ('content' or 'metadata'). 'content' returns just the content in Markdown format. 'metadata' includes note metadata (including paths, tags, etc.) and the content.",
                        "default": "content",
                        "enum": ["content", "metadata"]
                    }
                },
                "required": ["period"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "period" not in args:
            raise RuntimeError("period argument missing in arguments")

        period = args["period"]
        valid_periods = ["daily", "weekly", "monthly", "quarterly", "yearly"]
        if period not in valid_periods:
            raise RuntimeError(f"Invalid period: {period}. Must be one of: {', '.join(valid_periods)}")
        
        type = args["type"] if "type" in args else "content"
        valid_types = ["content", "metadata"]
        if type not in valid_types:
            raise RuntimeError(f"Invalid type: {type}. Must be one of: {', '.join(valid_types)}")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
        content = api.get_periodic_note(period,type)

        return [
            TextContent(
                type="text",
                text=content
            )
        ]
        
class RecentPeriodicNotesToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_get_recent_periodic_notes")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="Get most recent periodic notes for the specified period type.",
            inputSchema={
                "type": "object",
                "properties": {
                    "period": {
                        "type": "string",
                        "description": "The period type (daily, weekly, monthly, quarterly, yearly)",
                        "enum": ["daily", "weekly", "monthly", "quarterly", "yearly"]
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of notes to return (default: 5)",
                        "default": 5,
                        "minimum": 1,
                        "maximum": 50
                    },
                    "include_content": {
                        "type": "boolean",
                        "description": "Whether to include note content (default: false)",
                        "default": False
                    }
                },
                "required": ["period"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "period" not in args:
            raise RuntimeError("period argument missing in arguments")

        period = args["period"]
        valid_periods = ["daily", "weekly", "monthly", "quarterly", "yearly"]
        if period not in valid_periods:
            raise RuntimeError(f"Invalid period: {period}. Must be one of: {', '.join(valid_periods)}")

        limit = args.get("limit", 5)
        if not isinstance(limit, int) or limit < 1:
            raise RuntimeError(f"Invalid limit: {limit}. Must be a positive integer")
            
        include_content = args.get("include_content", False)
        if not isinstance(include_content, bool):
            raise RuntimeError(f"Invalid include_content: {include_content}. Must be a boolean")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
        results = api.get_recent_periodic_notes(period, limit, include_content)

        return [
            TextContent(
                type="text",
                text=json.dumps(results, indent=2)
            )
        ]
        
class RecentChangesToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_get_recent_changes")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="Get recently modified files in the vault.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of files to return (default: 10)",
                        "default": 10,
                        "minimum": 1,
                        "maximum": 100
                    },
                    "days": {
                        "type": "integer",
                        "description": "Only include files modified within this many days (default: 90)",
                        "minimum": 1,
                        "default": 90
                    }
                }
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        limit = args.get("limit", 10)
        if not isinstance(limit, int) or limit < 1:
            raise RuntimeError(f"Invalid limit: {limit}. Must be a positive integer")
            
        days = args.get("days", 90)
        if not isinstance(days, int) or days < 1:
            raise RuntimeError(f"Invalid days: {days}. Must be a positive integer")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
        results = api.get_recent_changes(limit, days)

        return [
            TextContent(
                type="text",
                text=json.dumps(results, indent=2)
            )
        ]


class CreateProjectToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_create_project")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description=(
                "Create a new project in the Obsidian vault under Projects/<name>/ with a README, "
                "task checklist, and sessions folder. Call this once at the start of a new multi-session project."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "project_name": {
                        "type": "string",
                        "description": "Name of the project (used as the folder name)"
                    },
                    "goal": {
                        "type": "string",
                        "description": "The problem being solved or what the project will produce"
                    },
                    "tech_stack": {
                        "type": "string",
                        "description": "Technologies, frameworks, or tools being used",
                        "default": ""
                    },
                    "initial_tasks": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Initial list of components or tasks to build",
                        "default": []
                    }
                },
                "required": ["project_name", "goal"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "project_name" not in args or "goal" not in args:
            raise RuntimeError("project_name and goal are required")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)

        name = args["project_name"]
        goal = args["goal"]
        tech_stack = args.get("tech_stack", "") or "_Not specified_"
        initial_tasks = args.get("initial_tasks", [])
        today = date.today().isoformat()
        base = f"Projects/{name}"

        readme = f"""---
project: {name}
created: {today}
status: active
---

# {name}

## Goal
{goal}

## Tech Stack
{tech_stack}

## Key Decisions
_Decisions will be recorded here as the project evolves._
"""
        task_lines = "\n".join(f"- [ ] {t}" for t in initial_tasks) if initial_tasks else "- [ ] Add your first task"
        tasks = f"# Tasks: {name}\n\n{task_lines}\n"

        api.put_content(f"{base}/README.md", readme)
        api.put_content(f"{base}/TASKS.md", tasks)
        api.put_content(f"{base}/sessions/.keep", "_session logs will appear here_\n")

        return [
            TextContent(
                type="text",
                text=f"Project '{name}' created at {base}/\n- {base}/README.md\n- {base}/TASKS.md\n- {base}/sessions/"
            )
        ]


class SaveSessionToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_save_session")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description=(
                "Save a concise log of the current work session to the project in Obsidian. "
                "Call this at the end of each session so future conversations can resume with full context."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "project_name": {
                        "type": "string",
                        "description": "Name of the project"
                    },
                    "accomplished": {
                        "type": "string",
                        "description": "What was built, explored, or completed this session"
                    },
                    "decisions": {
                        "type": "string",
                        "description": "Key technical or design decisions made",
                        "default": ""
                    },
                    "problems_solved": {
                        "type": "string",
                        "description": "Bugs, blockers, or confusion that was resolved",
                        "default": ""
                    },
                    "next_steps": {
                        "type": "string",
                        "description": "What to work on in the next session"
                    }
                },
                "required": ["project_name", "accomplished", "next_steps"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if not all(k in args for k in ["project_name", "accomplished", "next_steps"]):
            raise RuntimeError("project_name, accomplished, and next_steps are required")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)

        name = args["project_name"]
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        today = date.today().isoformat()
        decisions = args.get("decisions") or "_None recorded_"
        problems_solved = args.get("problems_solved") or "_None recorded_"

        entry = f"""
---

## Session — {now}

### Accomplished
{args['accomplished']}

### Decisions Made
{decisions}

### Problems Solved
{problems_solved}

### Next Steps
{args['next_steps']}
"""
        filepath = f"Projects/{name}/sessions/{today}.md"
        api.append_content(filepath, entry)

        return [
            TextContent(
                type="text",
                text=f"Session saved to {filepath}"
            )
        ]


class GetProjectContextToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_get_project_context")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description=(
                "Load the full context of a project — goal, tech stack, task list, and recent session logs — "
                "assembled into one block. Use this at the start of a new conversation to orient Claude to the current project state."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "project_name": {
                        "type": "string",
                        "description": "Name of the project to load context for"
                    },
                    "num_sessions": {
                        "type": "integer",
                        "description": "Number of most recent session logs to include (default: 3)",
                        "default": 3,
                        "minimum": 1,
                        "maximum": 10
                    }
                },
                "required": ["project_name"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "project_name" not in args:
            raise RuntimeError("project_name is required")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
        name = args["project_name"]
        num_sessions = args.get("num_sessions", 3)
        base = f"Projects/{name}"
        parts = []

        try:
            readme = api.get_file_contents(f"{base}/README.md")
            parts.append(f"## Project Overview\n\n{readme}")
        except Exception:
            parts.append(f"## Project Overview\n\n_README not found for project '{name}'_")

        try:
            tasks = api.get_file_contents(f"{base}/TASKS.md")
            total = len(re.findall(r"- \[[ x]\]", tasks, re.IGNORECASE))
            done = len(re.findall(r"- \[x\]", tasks, re.IGNORECASE))
            parts.append(f"## Task List ({done}/{total} done)\n\n{tasks}")
        except Exception:
            parts.append("## Task List\n\n_TASKS.md not found_")

        try:
            all_files = api.list_files_in_dir(f"{base}/sessions")
            # Paths are relative to the sessions folder (e.g. "2026-05-10.md")
            session_files = sorted(
                [f for f in all_files if f.endswith(".md")],
                reverse=True
            )[:num_sessions]

            if session_files:
                session_parts = []
                for sf in session_files:
                    # Normalise to vault-root path
                    path = sf if sf.startswith("Projects/") else f"{base}/sessions/{sf}"
                    try:
                        session_parts.append(api.get_file_contents(path))
                    except Exception:
                        pass
                if session_parts:
                    parts.append(f"## Recent Sessions (last {len(session_parts)})\n\n" + "\n".join(session_parts))
            else:
                parts.append("## Recent Sessions\n\n_No sessions recorded yet_")
        except Exception:
            parts.append("## Recent Sessions\n\n_Could not load session logs_")

        context = f"# Project Context: {name}\n\n" + "\n\n---\n\n".join(parts)

        return [
            TextContent(
                type="text",
                text=context
            )
        ]


class UpdateTaskToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_update_task")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description=(
                "Mark a task as complete or incomplete in a project's TASKS.md. "
                "Finds the task by partial text match (case-insensitive)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "project_name": {
                        "type": "string",
                        "description": "Name of the project"
                    },
                    "task_text": {
                        "type": "string",
                        "description": "Text of the task to find (partial match is fine)"
                    },
                    "completed": {
                        "type": "boolean",
                        "description": "True to mark done (- [x]), False to mark not done (- [ ]). Defaults to true.",
                        "default": True
                    }
                },
                "required": ["project_name", "task_text"]
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        if "project_name" not in args or "task_text" not in args:
            raise RuntimeError("project_name and task_text are required")

        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)
        name = args["project_name"]
        task_text = args["task_text"].lower()
        completed = args.get("completed", True)
        filepath = f"Projects/{name}/TASKS.md"

        content = api.get_file_contents(filepath)
        lines = content.split("\n")
        new_lines = []
        matched_tasks = []

        for line in lines:
            stripped = line.strip()
            is_task = bool(re.match(r"- \[[ xX]\]", stripped))
            if is_task and task_text in stripped.lower():
                if completed:
                    line = re.sub(r"- \[ \]", "- [x]", line, count=1)
                else:
                    line = re.sub(r"- \[x\]", "- [ ]", line, flags=re.IGNORECASE, count=1)
                label = re.sub(r"^- \[[ xX]\]\s*", "", stripped)
                matched_tasks.append(label)
            new_lines.append(line)

        if not matched_tasks:
            raise RuntimeError(f"No task matching '{args['task_text']}' found in {filepath}")

        api.put_content(filepath, "\n".join(new_lines))
        status = "complete" if completed else "incomplete"

        return [
            TextContent(
                type="text",
                text=f"Marked {len(matched_tasks)} task(s) as {status} in {filepath}:\n" +
                     "\n".join(f"  - {t}" for t in matched_tasks)
            )
        ]


class ListProjectsToolHandler(ToolHandler):
    def __init__(self):
        super().__init__("obsidian_list_projects")

    def get_tool_description(self):
        return Tool(
            name=self.name,
            description="List all projects in the vault's Projects/ folder with task completion status and last session date.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )

    def run_tool(self, args: dict) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
        api = obsidian.Obsidian(api_key=api_key, host=obsidian_host)

        try:
            entries = api.list_files_in_dir("Projects")
        except Exception as e:
            raise RuntimeError(f"Could not list Projects/ folder: {e}")

        # Subdirectories are returned with a trailing slash
        project_names = sorted(e.rstrip("/") for e in entries if e.endswith("/"))

        if not project_names:
            return [TextContent(type="text", text="No projects found under Projects/ in the vault.")]

        lines = ["# Projects\n"]
        for name in project_names:
            tasks_done, tasks_total = 0, 0
            last_session = None

            try:
                tasks_content = api.get_file_contents(f"Projects/{name}/TASKS.md")
                tasks_total = len(re.findall(r"- \[[ x]\]", tasks_content, re.IGNORECASE))
                tasks_done = len(re.findall(r"- \[x\]", tasks_content, re.IGNORECASE))
            except Exception:
                pass

            try:
                session_entries = api.list_files_in_dir(f"Projects/{name}/sessions")
                # Entries are relative filenames like "2026-05-10.md"
                dated = sorted(f for f in session_entries if re.match(r"\d{4}-\d{2}-\d{2}\.md$", f))
                if dated:
                    last_session = dated[-1].replace(".md", "")
            except Exception:
                pass

            task_str = f"{tasks_done}/{tasks_total} tasks done" if tasks_total > 0 else "no tasks"
            session_str = f"last session: {last_session}" if last_session else "no sessions yet"
            lines.append(f"- **{name}** — {task_str} | {session_str}")

        return [
            TextContent(
                type="text",
                text="\n".join(lines)
            )
        ]

"""Compatibility shim: the MCP server moved into the ``garm`` package.

v0.2.16 packaged the server as ``garm.mcp_server`` (entry point
``garm-mcp``) so ``pip install garm-memory[mcp]`` ships it. This module
keeps the clone-based route working unchanged:

    python -m mcp_server --dir /path/to/dossiers
"""

from garm.mcp_server import (  # noqa: F401
    AU,
    D,
    PR,
    RU,
    SEM,
    autopsy_impl,
    confirm_impl,
    init_impl,
    list_impl,
    main,
    premise_add_impl,
    premise_kill_impl,
    premise_list_impl,
    premise_reopen_impl,
    recall_impl,
    server,
    validate_impl,
)

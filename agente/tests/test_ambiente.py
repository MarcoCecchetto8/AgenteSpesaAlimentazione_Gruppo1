import sys


def test_versione_python():
    assert sys.version_info[:2] == (3, 12)


def test_import_librerie():
    from langgraph.graph import StateGraph
    from openai import AsyncOpenAI
    from mcp import ClientSession
    from mcp.server.fastmcp import FastMCP

    assert all([StateGraph, AsyncOpenAI, ClientSession, FastMCP])

---
inclusion: always
---

# MCP Tool Usage Guidelines

Use MCP servers and tools to ensure accurate, up-to-date implementations. Always consult documentation before writing code.

## Documentation & Library Reference

- **Context7**: Use `resolve_library_id` then `query_docs` for library documentation (FastAPI, Strands Agents, Pydantic, etc.)
- **Ref**: Use `ref_search_documentation` and `ref_read_url` for code examples and API references

## AWS Resources

- Use AWS documentation MCP tools for Bedrock, Strands Agents , DynamoDB, Cognito, and AgentCore
- Verify service availability and API signatures before implementation

## Web Research

- **Firecrawl**: Use `firecrawl_search` for general web queries, `firecrawl_scrape` for specific URLs
- Prioritize official documentation over blog posts

## Problem Solving

- Use `sequentialthinking` for complex multi-step problems or architectural decisions

## Implementation Workflow

1. Search relevant documentation before writing new code
2. Verify library APIs and method signatures are current
3. Cross-reference AWS service documentation for cloud integrations
4. Use web search when documentation is insufficient or outdated
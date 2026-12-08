# Agent rules

## No comments in code

Never add comments to code. This applies to every agent and every language in this repository:

- Python: no `#` comments and no docstrings.
- JavaScript and CSS: no `//` or `/* */` comments.
- Jinja and HTML templates: no `{# #}` or `<!-- -->` comments.
- No linter directives written as comments, such as `# noqa`. Change the code instead.

Put explanations in `docs/` or in the commit message. Leave comments that already exist in the code as they are unless asked to remove them.

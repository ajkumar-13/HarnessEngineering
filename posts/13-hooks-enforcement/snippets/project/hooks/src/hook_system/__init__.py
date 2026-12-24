"""A small hook system, the project of the post on hooks."""
from .hooks import Decision, HookRegistry, deny_list, gated_call, post_edit_tests

__all__ = ["Decision", "HookRegistry", "deny_list", "gated_call", "post_edit_tests"]

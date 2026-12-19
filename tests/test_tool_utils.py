"""Tests for tool_utils module."""

import json
from typing import Any
from unittest.mock import MagicMock

import pytest

from src.tools.jira_executor import CommandResult
from src.tools.tool_utils import (
    _build_jql_from_params,
    _convert_adf_to_text,
    _split_jql_order_by,
    add_comment,
    add_to_epic,
    add_to_sprint,
    assign_to_me,
    create_ticket,
    create_tickets,
    delete_comment,
    delete_ticket,
    edit_ticket,
    get_ticket,
    health_check,
    link_issues,
    list_sprints,
    list_tickets,
    list_transitions,
    move_ticket,
    open_ticket_in_browser,
    remove_from_epic,
    remove_from_sprint,
    update_comment,
    update_ticket_description,
)


class TestSplitJqlOrderBy:
    """Tests for _split_jql_order_by."""

    def test_no_order_by(self) -> None:
        jql, field, direction = _split_jql_order_by("project = NAB")
        assert jql == "project = NAB"
        assert field is None
        assert direction is None

    def test_order_by_desc(self) -> None:
        jql, field, direction = _split_jql_order_by(
            "project = NAB ORDER BY created DESC"
        )
        assert jql == "project = NAB"
        assert field == "created"
        assert direction == "desc"

    def test_order_by_asc(self) -> None:
        jql, field, direction = _split_jql_order_by(
            "status = Open ORDER BY updated ASC"
        )
        assert jql == "status = Open"
        assert field == "updated"
        assert direction == "asc"

    def test_none(self) -> None:
        assert _split_jql_order_by(None) == (None, None, None)


class TestBuildJqlFromParams:
    """Tests for _build_jql_from_params function."""

    def test_raw_jql_takes_precedence(self) -> None:
        """Test that raw JQL overrides other params."""
        jql = _build_jql_from_params(
            jql="project = TEST",
            assigned_to_me=True,
            status="Open",
        )
        assert jql == "project = TEST"

    def test_assigned_to_me_filter(self) -> None:
        """Test assigned_to_me filter."""
        jql = _build_jql_from_params(assigned_to_me=True)
        assert jql == "assignee = currentUser()"

    def test_unassigned_filter(self) -> None:
        """Test unassigned filter."""
        jql = _build_jql_from_params(unassigned=True)
        assert jql == "assignee is EMPTY"

    def test_status_filter(self) -> None:
        """Test status filter with normalization."""
        jql = _build_jql_from_params(status="in progress")
        assert jql == 'status = "In Progress"'

    def test_status_filter_custom(self) -> None:
        """Test status filter with custom status."""
        jql = _build_jql_from_params(status="Custom Status")
        assert jql == 'status = "Custom Status"'

    def test_project_filter(self) -> None:
        """Test project filter."""
        jql = _build_jql_from_params(project="TEST")
        assert jql == "project = TEST"

    def test_created_recently_filter(self) -> None:
        """Test created_recently filter."""
        jql = _build_jql_from_params(created_recently=True)
        assert jql == "created >= -7d"

    def test_updated_recently_filter(self) -> None:
        """Test updated_recently filter."""
        jql = _build_jql_from_params(updated_recently=True)
        assert jql == "updated >= -7d"

    def test_combined_filters(self) -> None:
        """Test multiple filters combined with AND."""
        jql = _build_jql_from_params(
            assigned_to_me=True,
            status="Open",
            project="TEST",
        )
        assert "assignee = currentUser()" in jql
        assert 'status = "Open"' in jql
        assert "project = TEST" in jql
        assert " AND " in jql

    def test_no_filters_returns_none(self) -> None:
        """Test that no filters returns None."""
        jql = _build_jql_from_params()
        assert jql is None

    def test_assigned_to_me_overrides_unassigned(self) -> None:
        """Test that assigned_to_me takes precedence over unassigned."""
        jql = _build_jql_from_params(assigned_to_me=True, unassigned=True)
        assert "currentUser()" in jql
        assert "EMPTY" not in jql


class TestConvertAdfToText:
    """Tests for _convert_adf_to_text function."""

    def test_simple_paragraph(self) -> None:
        """Test converting simple paragraph."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": "Hello world"}],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert result == "Hello world"

    def test_multiple_paragraphs(self) -> None:
        """Test converting multiple paragraphs."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": "First paragraph"}],
                },
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": "Second paragraph"}],
                },
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "First paragraph" in result
        assert "Second paragraph" in result

    def test_heading(self) -> None:
        """Test converting heading."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "heading",
                    "attrs": {"level": 2},
                    "content": [{"type": "text", "text": "My Heading"}],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert result == "## My Heading"

    def test_bullet_list(self) -> None:
        """Test converting bullet list."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "bulletList",
                    "content": [
                        {
                            "type": "listItem",
                            "content": [
                                {
                                    "type": "paragraph",
                                    "content": [
                                        {"type": "text", "text": "Item 1"}
                                    ],
                                }
                            ],
                        },
                        {
                            "type": "listItem",
                            "content": [
                                {
                                    "type": "paragraph",
                                    "content": [
                                        {"type": "text", "text": "Item 2"}
                                    ],
                                }
                            ],
                        },
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "- Item 1" in result
        assert "- Item 2" in result

    def test_ordered_list(self) -> None:
        """Test converting ordered list."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "orderedList",
                    "attrs": {"start": 1},
                    "content": [
                        {
                            "type": "listItem",
                            "content": [
                                {
                                    "type": "paragraph",
                                    "content": [
                                        {"type": "text", "text": "First"}
                                    ],
                                }
                            ],
                        },
                        {
                            "type": "listItem",
                            "content": [
                                {
                                    "type": "paragraph",
                                    "content": [
                                        {"type": "text", "text": "Second"}
                                    ],
                                }
                            ],
                        },
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "1. First" in result
        assert "2. Second" in result

    def test_code_block(self) -> None:
        """Test converting code block."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "codeBlock",
                    "attrs": {"language": "python"},
                    "content": [{"type": "text", "text": "print('hello')"}],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "```python" in result
        assert "print('hello')" in result
        assert "```" in result

    def test_text_marks_bold(self) -> None:
        """Test converting bold text."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "text": "bold text",
                            "marks": [{"type": "strong"}],
                        }
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "**bold text**" in result

    def test_text_marks_italic(self) -> None:
        """Test converting italic text."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "text": "italic text",
                            "marks": [{"type": "em"}],
                        }
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "*italic text*" in result

    def test_text_marks_code(self) -> None:
        """Test converting inline code."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "text": "code",
                            "marks": [{"type": "code"}],
                        }
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "`code`" in result

    def test_text_marks_strikethrough(self) -> None:
        """Test converting strikethrough text."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {
                            "type": "text",
                            "text": "deleted",
                            "marks": [{"type": "strike"}],
                        }
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "~~deleted~~" in result

    def test_horizontal_rule(self) -> None:
        """Test converting horizontal rule."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [{"type": "rule"}],
        }
        result = _convert_adf_to_text(adf)
        assert "---" in result

    def test_blockquote(self) -> None:
        """Test converting blockquote."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "blockquote",
                    "content": [
                        {
                            "type": "paragraph",
                            "content": [
                                {"type": "text", "text": "Quoted text"}
                            ],
                        }
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "> Quoted text" in result

    def test_hard_break(self) -> None:
        """Test converting hard break."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Line 1"},
                        {"type": "hardBreak"},
                        {"type": "text", "text": "Line 2"},
                    ],
                }
            ],
        }
        result = _convert_adf_to_text(adf)
        assert "Line 1\nLine 2" in result

    def test_empty_document(self) -> None:
        """Test converting empty document."""
        adf: dict[str, Any] = {
            "type": "doc",
            "version": 1,
            "content": [],
        }
        result = _convert_adf_to_text(adf)
        assert result == ""


class TestListTickets:
    """Tests for list_tickets function."""

    def test_list_tickets_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test listing tickets successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="TEST-1\tTest ticket 1\tOpen\tHigh\tBug\tJohn Doe\nTEST-2\tTest ticket 2\tDone\tMedium\tStory\t",
            stderr="",
            exit_code=0,
        )

        tickets = list_tickets()

        assert len(tickets) == 2
        assert tickets[0].key == "TEST-1"
        assert tickets[0].status == "Open"
        assert tickets[0].assignee == "John Doe"
        assert tickets[1].key == "TEST-2"
        assert tickets[1].assignee is None

    def test_list_tickets_with_filters(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test listing tickets with filters."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="TEST-1\tTest\tOpen\tHigh\tBug\t",
            stderr="",
            exit_code=0,
        )

        list_tickets(assigned_to_me=True, status="Open", project="TEST")

        # Verify the command args include JQL.
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--jql" in call_args

    def test_list_tickets_no_results(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test listing tickets with no results."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="No result found",
            exit_code=1,
        )

        tickets = list_tickets()

        assert tickets == []

    def test_list_tickets_with_limit(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test listing tickets with limit."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="TEST-1\tTest\tOpen\tHigh\tBug\t",
            stderr="",
            exit_code=0,
        )

        list_tickets(limit=10)

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--paginate" in call_args
        assert "0:10" in call_args

    def test_list_tickets_with_ordering(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test listing tickets with ordering."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="TEST-1\tTest\tOpen\tHigh\tBug\t",
            stderr="",
            exit_code=0,
        )

        list_tickets(order_by="created", order_direction="asc")

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--order-by" in call_args
        assert "created" in call_args
        assert "--reverse" in call_args

    def test_list_tickets_strips_order_by_from_jql(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """ORDER BY in JQL must become --order-by, not stay in --jql."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="TEST-1\tTest\tOpen\tHigh\tBug\t",
            stderr="",
            exit_code=0,
        )

        list_tickets(jql="project = NAB ORDER BY created DESC")

        call_args = mock_execute_jira_command.call_args[0][0]
        jql_idx = call_args.index("--jql")
        assert "ORDER" not in call_args[jql_idx + 1].upper()
        assert call_args[jql_idx + 1] == "project = NAB"
        assert "--order-by" in call_args
        assert "created" in call_args
        assert "--reverse" not in call_args  # DESC is default

    def test_list_tickets_jql_order_by_explicit_args_win(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.return_value = CommandResult(
            stdout="", stderr="", exit_code=0
        )
        list_tickets(
            jql="project = NAB ORDER BY updated DESC",
            order_by="priority",
            order_direction="asc",
        )
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args[call_args.index("--order-by") + 1] == "priority"
        assert "--reverse" in call_args

    def test_list_tickets_error(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test listing tickets with error."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Permission denied",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            list_tickets()

        assert "Failed to list tickets" in str(exc_info.value)


class TestGetTicket:
    """Tests for get_ticket function."""

    def test_get_ticket_success(
        self,
        mock_execute_jira_command: MagicMock,
        sample_raw_ticket_json: dict[str, Any],
    ) -> None:
        """Test getting ticket successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout=json.dumps(sample_raw_ticket_json),
            stderr="",
            exit_code=0,
        )

        ticket = get_ticket("TEST-123")

        assert ticket.key == "TEST-123"
        assert ticket.summary == "Test ticket summary"
        assert ticket.status == "Open"
        assert ticket.assignee == "John Doe"
        assert len(ticket.comments) == 1
        assert ticket.comments[0].id == "10001"

    def test_get_ticket_parent(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Sub-task parent key/summary are exposed on the detail model."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout=json.dumps(
                {
                    "key": "NAB-504",
                    "fields": {
                        "summary": "Sub",
                        "status": {"name": "Backlog"},
                        "priority": {"name": "Medium"},
                        "issuetype": {"name": "Sub-task"},
                        "created": "2026-12-19T08:42:33.292+0330",
                        "updated": "2026-12-19T08:42:33.292+0330",
                        "parent": {
                            "key": "NAB-503",
                            "fields": {"summary": "Parent task"},
                        },
                    },
                }
            ),
            stderr="",
            exit_code=0,
        )

        ticket = get_ticket("NAB-504", comments=0)

        assert ticket.parent_key == "NAB-503"
        assert ticket.parent_summary == "Parent task"

    def test_get_ticket_html_description_string(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Server/DC HTML descriptions must not be dropped."""
        html = '<p dir="ltr">Hello <b>world</b></p>'
        payload = {
            "key": "TEST-123",
            "fields": {
                "summary": "S",
                "status": {"name": "Open"},
                "priority": {"name": "Medium"},
                "issuetype": {"name": "Task"},
                "assignee": None,
                "reporter": {"displayName": "R"},
                "created": "2024-01-01T00:00:00.000+0000",
                "updated": "2024-01-01T00:00:00.000+0000",
                "description": html,
                "comment": {"comments": []},
            },
        }
        mock_execute_jira_command.return_value = CommandResult(
            stdout=json.dumps(payload),
            stderr="",
            exit_code=0,
        )

        ticket = get_ticket("TEST-123")

        assert ticket.description == html

    def test_get_ticket_with_comments(
        self,
        mock_execute_jira_command: MagicMock,
        sample_raw_ticket_json: dict[str, Any],
    ) -> None:
        """Test getting ticket with comments count."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout=json.dumps(sample_raw_ticket_json),
            stderr="",
            exit_code=0,
        )

        get_ticket("TEST-123", comments=10)

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--comments" in call_args
        assert "10" in call_args

    def test_get_ticket_not_found(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test getting nonexistent ticket."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Issue does not exist",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            get_ticket("INVALID-999")

        assert "Failed to get ticket" in str(exc_info.value)

    def test_get_ticket_invalid_json(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test getting ticket with invalid JSON response."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="not json",
            stderr="",
            exit_code=0,
        )

        with pytest.raises(ValueError) as exc_info:
            get_ticket("TEST-123")

        assert "Failed to parse" in str(exc_info.value)


class TestCreateTicket:
    """Tests for create_ticket function."""

    def test_create_ticket_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test creating ticket successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "TEST-456", "self": "https://jira.example.com/rest/api/2/issue/12345"}',
            stderr="",
            exit_code=0,
        )

        result = create_ticket(
            project="TEST",
            issue_type="Bug",
            summary="New bug",
        )

        assert result.success is True
        assert result.ticket_key == "TEST-456"

    def test_create_ticket_with_epic(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "TEST-1", "self": "https://example.com"}',
            stderr="",
            exit_code=0,
        )
        result = create_ticket(
            project="TEST",
            issue_type="Story",
            summary="Under epic",
            epic="NAB-53",
        )
        assert result.success is True
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--parent" in call_args
        assert "NAB-53" in call_args

    def test_create_ticket_subtask_with_parent(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Sub-task creation passes the parent task via --parent."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-504", "id": "17681"}',
            stderr="",
            exit_code=0,
        )

        result = create_ticket(
            project="NAB",
            issue_type="Sub-task",
            summary="Sub under task",
            parent="NAB-503",
        )

        assert result.success is True
        assert result.ticket_key == "NAB-504"
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--parent" in call_args
        assert "NAB-503" in call_args

    def test_create_ticket_subtask_requires_parent(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Sub-task without parent fails before running jira-cli."""
        result = create_ticket(
            project="NAB",
            issue_type="Sub-task",
            summary="Orphan sub-task",
        )

        assert result.success is False
        assert "parent is required" in result.error
        mock_execute_jira_command.assert_not_called()

    def test_create_ticket_parent_and_epic_conflict(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Conflicting parent=/epic= values fail fast."""
        result = create_ticket(
            project="NAB",
            issue_type="Sub-task",
            summary="Conflicting",
            parent="NAB-1",
            epic="NAB-2",
        )

        assert result.success is False
        assert "Conflicting parents" in result.error
        mock_execute_jira_command.assert_not_called()

    def test_create_ticket_parent_and_epic_same_value(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Same value via parent= and epic= is accepted (single alias)."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-9", "self": "https://example.com"}',
            stderr="",
            exit_code=0,
        )

        result = create_ticket(
            project="NAB",
            issue_type="Sub-task",
            summary="Alias",
            parent="NAB-3",
            epic="NAB-3",
        )

        assert result.success is True
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args.count("--parent") == 1
        assert call_args.count("NAB-3") == 1

    def test_create_ticket_url_fallback_from_server(
        self,
        mock_execute_jira_command: MagicMock,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """jira-cli >=1.7 --raw has no self; build the browse URL."""
        monkeypatch.setenv("JIRA_SERVER", "https://jira.example.com")
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-505", "id": "17682"}',
            stderr="",
            exit_code=0,
        )

        result = create_ticket(
            project="NAB", issue_type="Task", summary="No self field"
        )

        assert result.success is True
        assert result.ticket_url == ("https://jira.example.com/browse/NAB-505")

    def test_create_ticket_html_description_uses_rest(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """HTML descriptions are applied via REST after create."""
        from unittest.mock import patch

        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "TEST-789", "self": "https://example.com"}',
            stderr="",
            exit_code=0,
        )
        html = '<p dir="ltr">Body</p>'
        with patch(
            "src.tools.tool_utils._update_description_via_rest"
        ) as mock_rest:
            result = create_ticket(
                project="TEST",
                issue_type="Task",
                summary="HTML",
                description=html,
            )

        assert result.success is True
        mock_rest.assert_called_once_with("TEST-789", html)
        # Create must not pipe HTML through --template stdin.
        call_kwargs = mock_execute_jira_command.call_args[1]
        assert call_kwargs.get("stdin_input") is None

    def test_create_ticket_with_all_options(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test creating ticket with all options."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "TEST-456", "self": "https://example.com"}',
            stderr="",
            exit_code=0,
        )

        create_ticket(
            project="TEST",
            issue_type="Story",
            summary="New story",
            description="Description text",
            priority="High",
            assignee="john.doe",
            labels=["label1", "label2"],
            components=["comp1"],
        )

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--priority" in call_args
        assert "High" in call_args
        assert "--assignee" in call_args
        assert "--label" in call_args
        assert "--component" in call_args

    def test_create_ticket_with_custom_fields(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test creating a ticket with custom fields (name=value)."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "TEST-789", "self": "https://example.com"}',
            stderr="",
            exit_code=0,
        )

        result = create_ticket(
            project="TEST",
            issue_type="Task",
            summary="New task",
            custom_fields={"story-points": "3"},
        )

        assert result.success is True
        assert result.ticket_key == "TEST-789"
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--custom" in call_args
        assert "story-points=3" in call_args

    def test_create_ticket_epic_uses_epic_create(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Epic type routes to `epic create --name` and parses the URL."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout=("Epic created\nhttps://jira.example.com/browse/TEST-449\n"),
            stderr="",
            exit_code=0,
        )

        result = create_ticket(
            project="TEST",
            issue_type="Epic",
            summary="New epic",
            epic_name="Epic name",
        )

        assert result.success is True
        assert result.ticket_key == "TEST-449"
        assert result.ticket_url == ("https://jira.example.com/browse/TEST-449")
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args[0] == "epic"
        assert call_args[1] == "create"
        assert "--name" in call_args
        assert "Epic name" in call_args
        assert "--raw" not in call_args
        assert "--type" not in call_args

    def test_create_ticket_epic_requires_name(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Epic type without epic_name fails before running jira-cli."""
        result = create_ticket(
            project="TEST",
            issue_type="Epic",
            summary="New epic",
        )

        assert result.success is False
        assert "epic_name is required" in result.error
        mock_execute_jira_command.assert_not_called()

    def test_create_ticket_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test creating ticket with failure."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Project not found",
            exit_code=1,
        )

        result = create_ticket(
            project="INVALID",
            issue_type="Bug",
            summary="Test",
        )

        assert result.success is False
        assert "Project not found" in result.error


class TestCreateTickets:
    """Tests for create_tickets batch helper."""

    def test_create_tickets_batch_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.side_effect = [
            CommandResult(
                stdout='{"key": "NAB-100", "self": "https://j/100"}',
                stderr="",
                exit_code=0,
            ),
            CommandResult(
                stdout='{"key": "NAB-101", "self": "https://j/101"}',
                stderr="",
                exit_code=0,
            ),
        ]
        result = create_tickets(
            project="NAB",
            tickets=[
                {"issue_type": "Story", "summary": "S1"},
                {"issue_type": "Task", "summary": "T1"},
            ],
            epic="NAB-53",
            priority="High",
            labels=["udi"],
        )
        assert result.success is True
        assert result.created_keys == ["NAB-100", "NAB-101"]
        assert result.failed_count == 0
        assert mock_execute_jira_command.call_count == 2
        first_args = mock_execute_jira_command.call_args_list[0][0][0]
        assert "--parent" in first_args
        assert "NAB-53" in first_args
        assert "--priority" in first_args
        assert "High" in first_args

    def test_create_tickets_partial_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.side_effect = [
            CommandResult(
                stdout='{"key": "NAB-100", "self": "https://j/100"}',
                stderr="",
                exit_code=0,
            ),
            CommandResult(
                stdout="",
                stderr="boom",
                exit_code=1,
            ),
        ]
        result = create_tickets(
            project="NAB",
            tickets=[
                {"issue_type": "Story", "summary": "S1"},
                {"issue_type": "Task", "summary": "T1"},
            ],
        )
        assert result.success is False
        assert result.created_keys == ["NAB-100"]
        assert result.failed_count == 1

    def test_create_tickets_stop_on_error(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="fail",
            exit_code=1,
        )
        result = create_tickets(
            project="NAB",
            tickets=[
                {"issue_type": "Story", "summary": "S1"},
                {"issue_type": "Task", "summary": "T1"},
            ],
            stop_on_error=True,
        )
        assert result.success is False
        assert len(result.results) == 1
        assert mock_execute_jira_command.call_count == 1

    def test_create_tickets_per_item_epic_override(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-1", "self": "https://j/1"}',
            stderr="",
            exit_code=0,
        )
        create_tickets(
            project="NAB",
            tickets=[
                {
                    "issue_type": "Task",
                    "summary": "T1",
                    "epic": "NAB-99",
                }
            ],
            epic="NAB-53",
        )
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "NAB-99" in call_args
        assert "NAB-53" not in call_args

    def test_create_tickets_per_item_custom_fields(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Per-item custom_fields reach jira-cli as --custom name=value."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-2", "self": "https://j/2"}',
            stderr="",
            exit_code=0,
        )
        create_tickets(
            project="NAB",
            tickets=[
                {
                    "issue_type": "Story",
                    "summary": "S1",
                    "custom_fields": {"story-points": "5"},
                }
            ],
        )
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "story-points=5" in call_args

    def test_create_tickets_per_item_epic(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Per-item epic_name routes batch items to `epic create --name`."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="Epic created\nhttps://j/1/browse/NAB-3",
            stderr="",
            exit_code=0,
        )
        result = create_tickets(
            project="NAB",
            tickets=[
                {
                    "issue_type": "Epic",
                    "summary": "E1",
                    "epic_name": "Epic one",
                }
            ],
        )
        assert result.created_keys == ["NAB-3"]
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args[:2] == ["epic", "create"]
        assert "Epic one" in call_args

    def test_create_tickets_per_item_parent(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Per-item parent reaches jira-cli as --parent (sub-task)."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-2", "self": "https://j/2"}',
            stderr="",
            exit_code=0,
        )
        create_tickets(
            project="NAB",
            tickets=[
                {
                    "issue_type": "Sub-task",
                    "summary": "Sub 1",
                    "parent": "NAB-1",
                }
            ],
        )
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--parent" in call_args
        assert "NAB-1" in call_args

    def test_create_tickets_shared_parent_applies(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Shared parent applies to items that omit their own."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-2", "self": "https://j/2"}',
            stderr="",
            exit_code=0,
        )
        create_tickets(
            project="NAB",
            tickets=[{"issue_type": "Sub-task", "summary": "Sub 1"}],
            parent="NAB-1",
        )
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--parent" in call_args
        assert "NAB-1" in call_args

    def test_create_tickets_item_parent_overrides_shared(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Per-item parent wins over the shared parent."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout='{"key": "NAB-2", "self": "https://j/2"}',
            stderr="",
            exit_code=0,
        )
        create_tickets(
            project="NAB",
            tickets=[
                {
                    "issue_type": "Sub-task",
                    "summary": "Sub 1",
                    "parent": "NAB-9",
                }
            ],
            parent="NAB-1",
        )
        call_args = mock_execute_jira_command.call_args[0][0]
        assert "NAB-9" in call_args
        assert "NAB-1" not in call_args

    def test_create_tickets_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="non-empty"):
            create_tickets(project="NAB", tickets=[])

    def test_create_tickets_too_many_raises(self) -> None:
        tickets = [
            {"issue_type": "Task", "summary": f"T{i}"} for i in range(51)
        ]
        with pytest.raises(ValueError, match="At most 50"):
            create_tickets(project="NAB", tickets=tickets)


class TestMoveTicket:
    """Tests for move_ticket function."""

    def test_move_ticket_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test moving ticket successfully."""
        # First call: get current status.
        # Second call: move ticket.
        mock_execute_jira_command.side_effect = [
            CommandResult(
                stdout="TEST-123\tOpen",
                stderr="",
                exit_code=0,
            ),
            CommandResult(
                stdout="",
                stderr="",
                exit_code=0,
            ),
        ]

        result = move_ticket("TEST-123", "In Progress")

        assert result.success is True
        assert result.previous_status == "Open"
        assert result.new_status == "In Progress"

    def test_move_ticket_normalizes_status(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test moving ticket normalizes status."""
        mock_execute_jira_command.side_effect = [
            CommandResult(stdout="TEST-123\tOpen", stderr="", exit_code=0),
            CommandResult(stdout="", stderr="", exit_code=0),
        ]

        result = move_ticket("TEST-123", "in progress")

        assert result.new_status == "In Progress"

    def test_move_ticket_get_status_fails(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test moving ticket when getting status fails."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Ticket not found",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            move_ticket("INVALID-123", "Done")

        assert "Failed to get current status" in str(exc_info.value)


class TestAddComment:
    """Tests for add_comment function."""

    def test_add_comment_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test adding plain-text comment successfully via jira-cli."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = add_comment("TEST-123", "This is a comment")

        assert result.success is True
        assert result.ticket_key == "TEST-123"

        # Plain comments use positional body (no stdin).
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args == [
            "issue",
            "comment",
            "add",
            "TEST-123",
            "This is a comment",
            "--no-input",
        ]

    def test_add_comment_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test adding comment with failure."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Permission denied",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            add_comment("TEST-123", "Comment")

        assert "Failed to add comment" in str(exc_info.value)

    def test_add_comment_html_uses_rest(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """HTML comments should bypass jira-cli ToJiraMD via REST."""
        from unittest.mock import patch

        html = '<p dir="ltr"><b>Styled</b> comment</p>'
        with patch("src.tools.tool_utils._add_comment_via_rest") as mock_rest:
            result = add_comment("TEST-123", html)

        assert result.success is True
        mock_rest.assert_called_once_with("TEST-123", html)
        mock_execute_jira_command.assert_not_called()


class TestUpdateComment:
    """Tests for update_comment function."""

    def test_update_comment_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test updating a comment via REST."""
        from unittest.mock import patch

        with patch(
            "src.tools.tool_utils._update_comment_via_rest"
        ) as mock_rest:
            result = update_comment("TEST-123", "10001", "Updated body")

        assert result.success is True
        assert result.comment_id == "10001"
        assert "updated comment 10001" in result.message.lower()
        mock_rest.assert_called_once_with("TEST-123", "10001", "Updated body")
        mock_execute_jira_command.assert_not_called()

    def test_update_comment_html_preserves_markup(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """HTML updates should note preserved markup."""
        from unittest.mock import patch

        html = '<p dir="ltr">Updated</p>'
        with patch("src.tools.tool_utils._update_comment_via_rest"):
            result = update_comment("TEST-123", "10001", html)

        assert "preserved markup" in result.message
        mock_execute_jira_command.assert_not_called()

    def test_update_comment_requires_id(self) -> None:
        """Empty comment_id should raise."""
        with pytest.raises(ValueError, match="comment_id is required"):
            update_comment("TEST-123", "  ", "body")

    def test_update_comment_requires_body(self) -> None:
        """Empty body should raise."""
        with pytest.raises(ValueError, match="non-empty"):
            update_comment("TEST-123", "10001", "   ")


class TestDeleteComment:
    """Tests for delete_comment function."""

    def test_delete_comment_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test deleting a comment via REST."""
        from unittest.mock import patch

        with patch(
            "src.tools.tool_utils._delete_comment_via_rest"
        ) as mock_rest:
            result = delete_comment("TEST-123", "10001")

        assert result.success is True
        assert result.comment_id == "10001"
        assert "deleted comment 10001" in result.message.lower()
        mock_rest.assert_called_once_with("TEST-123", "10001")
        mock_execute_jira_command.assert_not_called()

    def test_delete_comment_requires_id(self) -> None:
        """Empty comment_id should raise."""
        with pytest.raises(ValueError, match="comment_id is required"):
            delete_comment("TEST-123", "")


class TestAssignToMe:
    """Tests for assign_to_me function."""

    def test_assign_to_me_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test assigning ticket to current user successfully."""
        mock_execute_jira_command.side_effect = [
            CommandResult(
                stdout="john.doe@example.com", stderr="", exit_code=0
            ),
            CommandResult(stdout="", stderr="", exit_code=0),
        ]

        result = assign_to_me("TEST-123")

        assert result.success is True
        assert result.assignee == "john.doe@example.com"
        assert result.ticket_key == "TEST-123"

    def test_assign_to_me_get_user_fails(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test assigning when getting current user fails."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Auth error",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            assign_to_me("TEST-123")

        assert "Failed to get current user" in str(exc_info.value)

    def test_assign_to_me_empty_user(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test assigning when current user is empty."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        with pytest.raises(ValueError) as exc_info:
            assign_to_me("TEST-123")

        assert "Unable to determine current user" in str(exc_info.value)


class TestDeleteTicket:
    """Tests for delete_ticket function."""

    def test_delete_ticket_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test deleting a ticket successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = delete_ticket("TEST-123")

        assert result.success is True
        assert result.ticket_key == "TEST-123"
        assert result.cascade is False
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args == ["issue", "delete", "TEST-123"]

    def test_delete_ticket_cascade(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test deleting a ticket with cascade."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = delete_ticket("TEST-123", cascade=True)

        assert result.success is True
        assert result.cascade is True
        assert "subtasks" in result.message
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args == ["issue", "delete", "TEST-123", "--cascade"]

    def test_delete_ticket_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test delete failure raises ValueError."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Permission denied",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            delete_ticket("TEST-123")

        assert "Failed to delete ticket" in str(exc_info.value)


class TestAddToEpic:
    """Tests for add_to_epic / remove_from_epic."""

    def test_add_to_epic_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.return_value = CommandResult(
            stdout="", stderr="", exit_code=0
        )
        result = add_to_epic("NAB-53", ["NAB-54", "NAB-55"])
        assert result.success is True
        assert result.epic_key == "NAB-53"
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args == ["epic", "add", "NAB-53", "NAB-54", "NAB-55"]

    def test_remove_from_epic_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.return_value = CommandResult(
            stdout="", stderr="", exit_code=0
        )
        result = remove_from_epic(["NAB-54"])
        assert result.success is True
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args == ["epic", "remove", "NAB-54"]


class TestLinkIssues:
    """Tests for link_issues."""

    def test_link_issues_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        mock_execute_jira_command.return_value = CommandResult(
            stdout="", stderr="", exit_code=0
        )
        result = link_issues("NAB-60", "NAB-54", "Relates")
        assert result.success is True
        assert result.link_type == "Relates"
        call_args = mock_execute_jira_command.call_args[0][0]
        assert call_args == [
            "issue",
            "link",
            "NAB-60",
            "NAB-54",
            "Relates",
        ]


class TestListTransitions:
    """Tests for list_transitions."""

    def test_list_transitions_success(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def fake_rest(
            method: str, path: str, payload: dict | None = None
        ) -> dict:
            assert method == "GET"
            assert path.endswith("/transitions")
            return {
                "transitions": [
                    {
                        "id": "11",
                        "name": "Selected for Development",
                        "to": {"name": "Selected for Development"},
                    },
                    {
                        "id": "21",
                        "name": "Done",
                        "to": {"name": "Done"},
                    },
                ]
            }

        monkeypatch.setattr("src.tools.tool_utils._jira_rest_json", fake_rest)
        result = list_transitions("NAB-53")
        assert result.ticket_key == "NAB-53"
        assert len(result.transitions) == 2
        assert result.transitions[0].name == "Selected for Development"
        assert result.transitions[1].to_status == "Done"


class TestHealthCheck:
    """Tests for health_check."""

    def test_health_check_ok(
        self,
        mock_execute_jira_command: MagicMock,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            "src.tools.jira_executor.get_jira_cli_path",
            lambda: "/snap/bin/jira-cli",
        )
        monkeypatch.setattr(
            "src.tools.tool_utils._resolve_jira_server",
            lambda: "http://jira.example",
        )

        def fake_exec(args: list[str]) -> CommandResult:
            if args == ["version"]:
                return CommandResult(
                    stdout='(Version="v1.7.0", ...)',
                    stderr="",
                    exit_code=0,
                )
            if args == ["me"]:
                return CommandResult(stdout="alice", stderr="", exit_code=0)
            return CommandResult(stdout="", stderr="unexpected", exit_code=1)

        mock_execute_jira_command.side_effect = fake_exec
        result = health_check()
        assert result.ok is True
        assert result.current_user == "alice"
        assert not any("< 1.6.0" in w for w in result.warnings)

    def test_health_check_old_cli(
        self,
        mock_execute_jira_command: MagicMock,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        monkeypatch.setattr(
            "src.tools.jira_executor.get_jira_cli_path",
            lambda: "/usr/bin/jira",
        )
        monkeypatch.setattr(
            "src.tools.tool_utils._resolve_jira_server",
            lambda: "http://jira.example",
        )

        def fake_exec(args: list[str]) -> CommandResult:
            if args == ["version"]:
                return CommandResult(
                    stdout='(Version="v1.5.2", ...)',
                    stderr="",
                    exit_code=0,
                )
            if args == ["me"]:
                return CommandResult(stdout="alice", stderr="", exit_code=0)
            return CommandResult(stdout="", stderr="unexpected", exit_code=1)

        mock_execute_jira_command.side_effect = fake_exec
        result = health_check()
        assert result.ok is False
        assert any("< 1.6.0" in w for w in result.warnings)


class TestOpenTicketInBrowser:
    """Tests for open_ticket_in_browser function."""

    def test_open_ticket_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test opening ticket in browser successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = open_ticket_in_browser("TEST-123")

        assert "Successfully opened" in result
        assert "TEST-123" in result

    def test_open_ticket_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test opening ticket with failure."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Error opening browser",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            open_ticket_in_browser("TEST-123")

        assert "Failed to open ticket" in str(exc_info.value)


class TestUpdateTicketDescription:
    """Tests for update_ticket_description function."""

    def test_update_description_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test updating ticket description successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = update_ticket_description("TEST-123", "New description")

        assert result.success is True
        assert result.ticket_key == "TEST-123"

        # Verify stdin_input was passed.
        call_kwargs = mock_execute_jira_command.call_args[1]
        assert call_kwargs["stdin_input"] == "New description"

    def test_update_description_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test updating description with failure."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Permission denied",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            update_ticket_description("TEST-123", "Description")

        assert "Failed to update ticket" in str(exc_info.value)


class TestListSprints:
    """Tests for list_sprints function (Agile REST API)."""

    @staticmethod
    def _page(values: list[dict], is_last: bool = True) -> dict:
        return {"values": values, "isLast": is_last}

    def test_list_sprints_success(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test listing sprints from a specific board."""
        calls: list[str] = []

        def fake_rest(method: str, path: str, payload: dict | None = None):
            calls.append(path)
            return self._page(
                [
                    {
                        "id": 118,
                        "name": "NAB-Scrum-Sp1",
                        "state": "active",
                        "startDate": "2026-10-20T14:46:00.000+03:30",
                        "endDate": "2026-11-02T14:46:00.000+03:30",
                        "goal": "Ship it",
                    },
                    {
                        "id": 119,
                        "name": "NAB-Scrum-Sp2",
                        "state": "future",
                    },
                ]
            )

        monkeypatch.setattr("src.tools.tool_utils._jira_rest_json", fake_rest)

        result = list_sprints(board_id=36)

        assert len(result.sprints) == 2
        assert result.sprints[0].id == 118
        assert result.sprints[0].name == "NAB-Scrum-Sp1"
        assert result.sprints[0].state == "active"
        assert result.sprints[0].goal == "Ship it"
        assert result.sprints[0].start_date == "2026-10-20T14:46:00.000+03:30"
        assert result.sprints[1].id == 119
        assert result.sprints[1].end_date is None
        assert calls and "/rest/agile/1.0/board/36/sprint" in calls[0]

    def test_list_sprints_with_state_filter(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """State filter should be forwarded to the Agile API."""
        calls: list[str] = []

        def fake_rest(method: str, path: str, payload: dict | None = None):
            calls.append(path)
            return self._page([])

        monkeypatch.setattr("src.tools.tool_utils._jira_rest_json", fake_rest)

        list_sprints(board_id=36, state="active,future")

        assert "state=active%2Cfuture" in calls[0]

    def test_list_sprints_with_limit(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Limit should cap results even if the API returns more."""
        values = [
            {"id": i, "name": f"Sprint {i}", "state": "closed"}
            for i in range(1, 6)
        ]
        calls: list[str] = []

        def fake_rest(method: str, path: str, payload: dict | None = None):
            calls.append(path)
            return self._page(values)

        monkeypatch.setattr("src.tools.tool_utils._jira_rest_json", fake_rest)

        result = list_sprints(board_id=36, limit=2)

        assert [s.id for s in result.sprints] == [1, 2]
        assert "maxResults=2" in calls[0]

    def test_list_sprints_paginates(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Follow startAt until isLast is true."""
        pages = [
            self._page(
                [{"id": 1, "name": "S1", "state": "closed"}], is_last=False
            ),
            self._page(
                [{"id": 2, "name": "S2", "state": "active"}], is_last=True
            ),
        ]
        calls: list[str] = []

        def fake_rest(method: str, path: str, payload: dict | None = None):
            calls.append(path)
            return pages.pop(0)

        monkeypatch.setattr("src.tools.tool_utils._jira_rest_json", fake_rest)

        result = list_sprints(board_id=36, limit=10)

        assert [s.id for s in result.sprints] == [1, 2]
        assert len(calls) == 2
        assert "startAt=0" in calls[0]
        assert "startAt=1" in calls[1]

    def test_list_sprints_no_results(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Empty board or filter should return an empty list, not an error."""

        def fake_rest(method: str, path: str, payload: dict | None = None):
            return self._page([])

        monkeypatch.setattr("src.tools.tool_utils._jira_rest_json", fake_rest)

        result = list_sprints(board_id=36)

        assert result.sprints == []

    def test_list_sprints_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """REST failures should surface as a list_sprints error."""

        def fake_rest(method: str, path: str, payload: dict | None = None):
            raise ValueError("HTTP 404: board not found")

        monkeypatch.setattr("src.tools.tool_utils._jira_rest_json", fake_rest)

        with pytest.raises(ValueError) as exc_info:
            list_sprints(board_id=999999)

        assert "Failed to list sprints" in str(exc_info.value)
        assert "404" in str(exc_info.value)


class TestAddToSprint:
    """Tests for add_to_sprint function."""

    def test_add_to_sprint_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test adding ticket to sprint successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = add_to_sprint("TEST-123", sprint_id=456)

        assert result.success is True
        assert result.ticket_key == "TEST-123"
        assert result.sprint_id == 456
        assert "Successfully added TEST-123 to sprint 456" in result.message

    def test_add_to_sprint_command_args(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test add_to_sprint command arguments."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        add_to_sprint("TEST-123", sprint_id=789)

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "sprint" in call_args
        assert "add" in call_args
        assert "789" in call_args
        assert "TEST-123" in call_args

    def test_add_to_sprint_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test adding ticket to sprint with failure."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Sprint not found",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            add_to_sprint("TEST-123", sprint_id=999)

        assert "Failed to add TEST-123 to sprint 999" in str(exc_info.value)


class TestRemoveFromSprint:
    """Tests for remove_from_sprint function."""

    def test_remove_from_sprint_success(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test removing ticket from sprint successfully."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = remove_from_sprint("TEST-123")

        assert result.success is True
        assert result.ticket_key == "TEST-123"
        assert "Successfully removed TEST-123 from its sprint" in result.message

    def test_remove_from_sprint_command_args(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test remove_from_sprint command arguments."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        remove_from_sprint("TEST-456")

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "issue" in call_args
        assert "edit" in call_args
        assert "TEST-456" in call_args
        assert "--custom" in call_args
        assert "sprint=" in call_args
        assert "--no-input" in call_args

    def test_remove_from_sprint_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test removing ticket from sprint with failure."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Ticket not found",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            remove_from_sprint("INVALID-999")

        assert "Failed to remove INVALID-999 from sprint" in str(exc_info.value)


class TestEditTicket:
    """Tests for edit_ticket function."""

    def test_edit_ticket_summary(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket summary."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", summary="New summary")

        assert result.success is True
        assert result.ticket_key == "TEST-123"
        assert "summary" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--summary" in call_args
        assert "New summary" in call_args

    def test_edit_ticket_priority(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket priority."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", priority="High")

        assert result.success is True
        assert "priority" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--priority" in call_args
        assert "High" in call_args

    def test_edit_ticket_assignee(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket assignee."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", assignee="john.doe")

        assert result.success is True
        assert "assignee" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--assignee" in call_args
        assert "john.doe" in call_args

    def test_edit_ticket_unassign(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test unassigning ticket."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", assignee="")

        assert result.success is True
        assert "assignee" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--assignee" in call_args
        assert "x" in call_args

    def test_edit_ticket_labels(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket labels."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", labels=["bug", "urgent"])

        assert result.success is True
        assert "labels" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        label_count = call_args.count("--label")
        assert label_count == 2

    def test_edit_ticket_add_labels(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test adding labels to ticket."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", add_labels=["new-label"])

        assert result.success is True
        assert "labels (added)" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--label" in call_args
        assert "new-label" in call_args
        assert "+new-label" not in call_args

    def test_edit_ticket_remove_labels(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test removing labels from ticket."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", remove_labels=["old-label"])

        assert result.success is True
        assert "labels (removed)" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--label" in call_args
        assert "-old-label" in call_args

    def test_edit_ticket_components(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket components."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", components=["backend", "api"])

        assert result.success is True
        assert "components" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        component_count = call_args.count("--component")
        assert component_count == 2

    def test_edit_ticket_fix_versions(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket fix versions."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", fix_versions=["1.0.0", "1.1.0"])

        assert result.success is True
        assert "fix_versions" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        version_count = call_args.count("--fix-version")
        assert version_count == 2

    def test_edit_ticket_parent(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket parent."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket("TEST-123", parent="TEST-100")

        assert result.success is True
        assert "parent" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        assert "--parent" in call_args
        assert "TEST-100" in call_args

    def test_edit_ticket_custom_fields(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket custom fields."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket(
            "TEST-123",
            custom_fields={"customfield_10001": "value1", "story_points": "5"},
        )

        assert result.success is True
        assert "custom:customfield_10001" in result.updated_fields
        assert "custom:story_points" in result.updated_fields

        call_args = mock_execute_jira_command.call_args[0][0]
        custom_count = call_args.count("--custom")
        assert custom_count == 2

    def test_edit_ticket_multiple_fields(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing multiple ticket fields at once."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="",
            exit_code=0,
        )

        result = edit_ticket(
            "TEST-123",
            summary="Updated summary",
            priority="Critical",
            assignee="jane.doe",
            labels=["critical-bug"],
        )

        assert result.success is True
        assert "summary" in result.updated_fields
        assert "priority" in result.updated_fields
        assert "assignee" in result.updated_fields
        assert "labels" in result.updated_fields

    def test_edit_ticket_no_fields_specified(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket with no fields specified."""
        result = edit_ticket("TEST-123")

        assert result.success is False
        assert "No fields specified to update" in result.message
        assert result.updated_fields == []

        # Verify command was not called.
        mock_execute_jira_command.assert_not_called()

    def test_edit_ticket_failure(
        self, mock_execute_jira_command: MagicMock
    ) -> None:
        """Test editing ticket with failure."""
        mock_execute_jira_command.return_value = CommandResult(
            stdout="",
            stderr="Permission denied",
            exit_code=1,
        )

        with pytest.raises(ValueError) as exc_info:
            edit_ticket("TEST-123", summary="New summary")

        assert "Failed to edit ticket TEST-123" in str(exc_info.value)

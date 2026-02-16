class AuthEvents:
    """Authentication related events"""
    SIGNUP = "auth.signup"
    LOGIN = "auth.login"
    VERIFY_TOKEN = "auth.verify"

class NoteEvents:
    """Note related events"""
    # Commands (request-reply)
    CREATE = "notes.create"
    GET = "notes.get"
    LIST = "notes.list"
    UPDATE = "notes.update"
    DELETE = "notes.delete"
    
    # Events (pub-sub)
    CREATED = "events.note.created"
    UPDATED = "events.note.updated"
    DELETED = "events.note.deleted"

class GrammarEvents:
    """Grammar check events"""
    CHECK = "grammar.check"
    CHECKED = "events.grammar.checked"
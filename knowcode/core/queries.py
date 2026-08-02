QUERIES = {
    "symbols": {
        "python": """
            (function_definition name: (identifier)) @function.def
            (class_definition name: (identifier)) @class.def
        """,
        "javascript": """
            (function_declaration name: (identifier)) @function.def
            (class_declaration name: (identifier)) @class.def
            (method_definition name: (property_identifier)) @method.def
        """,
        "typescript": """
            (function_declaration name: (identifier)) @function.def
            (class_declaration name: (type_identifier)) @class.def
            (method_definition name: (property_identifier)) @method.def
            (interface_declaration name: (type_identifier)) @interface.def
            (type_alias_declaration name: (type_identifier)) @type.def
        """,
        "tsx": """
            (function_declaration name: (identifier)) @function.def
            (class_declaration name: (type_identifier)) @class.def
            (method_definition name: (property_identifier)) @method.def
            (interface_declaration name: (type_identifier)) @interface.def
            (type_alias_declaration name: (type_identifier)) @type.def
        """,
        "go": """
            (function_declaration name: (identifier)) @function.def
            (method_declaration name: (field_identifier)) @method.def
            (type_spec name: (type_identifier)) @type.def
        """,
        "rust": """
            (function_item name: (identifier)) @function.def
            (struct_item name: (type_identifier)) @struct.def
            (enum_item name: (type_identifier)) @enum.def
            (impl_item) @impl.def
        """,
        "c": """
            (function_definition declarator: (function_declarator declarator: (identifier))) @function.def
        """,
        "cpp": """
            (function_definition declarator: (function_declarator declarator: (identifier))) @function.def
            (class_specifier name: (type_identifier)) @class.def
            (struct_specifier name: (type_identifier)) @struct.def
        """,
        "java": """
            (class_declaration name: (identifier)) @class.def
            (interface_declaration name: (identifier)) @interface.def
            (method_declaration name: (identifier)) @method.def
            (constructor_declaration name: (identifier)) @constructor.def
        """,
    },
    "calls": {
        "python": """
            (call function: (identifier)) @call
            (call function: (attribute attribute: (identifier))) @call
        """,
        "javascript": """
            (call_expression function: (identifier)) @call
            (call_expression function: (member_expression property: (property_identifier))) @call
        """,
        "typescript": """
            (call_expression function: (identifier)) @call
            (call_expression function: (member_expression property: (property_identifier))) @call
        """,
        "tsx": """
            (call_expression function: (identifier)) @call
            (call_expression function: (member_expression property: (property_identifier))) @call
        """,
    },
    "complexity": {
        "python": """
            (if_statement) @branch
            (elif_clause) @branch
            (else_clause) @branch
            (for_statement) @branch
            (while_statement) @branch
            (with_statement) @branch
            (try_statement) @branch
            (except_clause) @branch
            (match_statement) @branch
            (case_pattern) @branch
        """,
        "javascript": """
            (if_statement) @branch
            (else_clause) @branch
            (for_statement) @branch
            (for_in_statement) @branch
            (for_of_statement) @branch
            (while_statement) @branch
            (do_statement) @branch
            (switch_statement) @branch
            (case_clause) @branch
            (conditional_expression) @branch
        """,
        "typescript": """
            (if_statement) @branch
            (else_clause) @branch
            (for_statement) @branch
            (for_in_statement) @branch
            (for_of_statement) @branch
            (while_statement) @branch
            (do_statement) @branch
            (switch_statement) @branch
            (case_clause) @branch
            (conditional_expression) @branch
        """,
    },
}

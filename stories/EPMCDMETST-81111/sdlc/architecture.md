Design: Architecture Overview for Epic EPMCDMETST-81111

    graph TD
        subgraph User
            UI+Web UI (Jinja2)
            APIClient+API Client
        end

        UB -->|Upload .docx| API(FastAPI Backend)
        APIClient --> API 

        API -->| Store File| Uploads([data/uploads/])
        API -->| Trigger Pipeline| Pipeline Engine
        Pipeline -->|Validate| Validator(Validator)
        Validator -->|Detect Duplicates| ValidationReport(Validation Report)
        Pipeline -->|Generate YAML | Output(data/output/<run_id>/)
        API -->|Persist Run| SQLite(SQLite DB)
        API -->| Fetch Run History | SQLite
        API -->|Fetch Results| Output
        UI -->| Show Run List | API 
        UI -->|Show Validation Report | API 
        UI -->|Download YALL | API 


 ---

## Epic: EPMCDmetST-81111

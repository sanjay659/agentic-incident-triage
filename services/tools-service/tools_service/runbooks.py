def get_runbook(issue_type: str):
    # Mock runbook content. Replace with Confluence/SharePoint/Git repo later.
    return {
        "issue_type": issue_type,
        "steps": [
            "Check recent deployments within last 60 minutes",
            "Inspect error rate and latency dashboards",
            "If confirmed bad deploy, rollback",
            "If DB saturation, scale DB or reduce traffic",
        ],
        "owner_team": "SRE",
    }
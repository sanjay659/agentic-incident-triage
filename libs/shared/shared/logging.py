import logging
import sys


class CorrelationFilter(logging.Filter):
    """Adds a default correlation_id if not provided."""
    def filter(self, record):
        if not hasattr(record, 'correlation_id'):
            record.correlation_id = '-'
        return True


def setup_logging():
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    
    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s [%(correlation_id)s] %(message)s"
    )
    handler.setFormatter(formatter)
    handler.addFilter(CorrelationFilter())
    
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
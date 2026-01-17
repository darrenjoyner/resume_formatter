"""Security checklist validation"""

from typing import List, Dict, Any
from enum import Enum
from app.config import settings


class ChecklistStatus(str, Enum):
    """Checklist item status"""
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"
    NOT_APPLICABLE = "n/a"


class SecurityChecklistItem:
    """A security checklist item"""
    def __init__(
        self,
        category: str,
        item: str,
        description: str,
        check_fn,
        required: bool = True
    ):
        self.category = category
        self.item = item
        self.description = description
        self.check_fn = check_fn
        self.required = required
        self.status: ChecklistStatus = ChecklistStatus.NOT_APPLICABLE
        self.details: str = ""
    
    def run_check(self) -> ChecklistStatus:
        """Run the security check"""
        try:
            result = self.check_fn()
            if isinstance(result, tuple):
                self.status, self.details = result
            elif isinstance(result, bool):
                self.status = ChecklistStatus.PASS if result else ChecklistStatus.FAIL
                self.details = ""
            else:
                self.status = result
            return self.status
        except Exception as e:
            self.status = ChecklistStatus.FAIL
            self.details = f"Check failed with error: {str(e)}"
            return self.status


class SecurityChecklist:
    """Security compliance checklist"""
    
    def __init__(self):
        self.items: List[SecurityChecklistItem] = []
        self._initialize_checks()
    
    def _initialize_checks(self):
        """Initialize security checklist items"""
        
        # Data Handling & Privacy
        self.items.append(SecurityChecklistItem(
            category="Data Handling & Privacy",
            item="Auto-delete enabled",
            description="Automatic deletion of uploaded files and outputs",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.auto_delete_enabled
                else (ChecklistStatus.FAIL, "Auto-delete is disabled")
            ),
            required=True
        ))
        
        self.items.append(SecurityChecklistItem(
            category="Data Handling & Privacy",
            item="Data retention configured",
            description="Data retention period is set",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.data_retention_hours > 0
                else (ChecklistStatus.WARNING, "Data retention not configured")
            ),
            required=True
        ))
        
        # Access Control
        self.items.append(SecurityChecklistItem(
            category="Access Control",
            item="Secret key configured",
            description="Application secret key is set (not default)",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.secret_key != "change-me-in-production"
                else (ChecklistStatus.FAIL, "Using default secret key")
            ),
            required=True
        ))
        
        self.items.append(SecurityChecklistItem(
            category="Access Control",
            item="Token expiration configured",
            description="Access token expiration is set",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.access_token_expire_minutes > 0
                else (ChecklistStatus.FAIL, "Token expiration not configured")
            ),
            required=True
        ))
        
        # File Upload Security
        self.items.append(SecurityChecklistItem(
            category="File Upload Security",
            item="File size limits configured",
            description="Maximum file size limits are enforced",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.max_single_file_size_mb > 0
                else (ChecklistStatus.WARNING, "File size limits not configured")
            ),
            required=True
        ))
        
        self.items.append(SecurityChecklistItem(
            category="File Upload Security",
            item="Batch size limits configured",
            description="Maximum batch size limits are enforced",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.max_files_per_batch > 0
                else (ChecklistStatus.WARNING, "Batch size limits not configured")
            ),
            required=True
        ))
        
        # Processing Environment
        self.items.append(SecurityChecklistItem(
            category="Processing Environment",
            item="Processing timeout configured",
            description="Processing timeout prevents hanging operations",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.processing_timeout_seconds > 0
                else (ChecklistStatus.WARNING, "Processing timeout not configured")
            ),
            required=True
        ))
        
        self.items.append(SecurityChecklistItem(
            category="Processing Environment",
            item="Resource caps configured",
            description="Memory and CPU caps are set",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.memory_cap_mb > 0 and settings.cpu_cap_percent > 0
                else (ChecklistStatus.WARNING, "Resource caps not fully configured")
            ),
            required=True
        ))
        
        # Production Environment
        self.items.append(SecurityChecklistItem(
            category="Production Environment",
            item="Debug mode disabled",
            description="Debug mode should be disabled in production",
            check_fn=lambda: (
                ChecklistStatus.PASS if not settings.debug
                else (ChecklistStatus.WARNING, "Debug mode is enabled")
            ),
            required=False
        ))
        
        self.items.append(SecurityChecklistItem(
            category="Production Environment",
            item="Production environment",
            description="Application is running in production environment",
            check_fn=lambda: (
                ChecklistStatus.PASS if settings.environment == "production"
                else (ChecklistStatus.WARNING, f"Running in {settings.environment} environment")
            ),
            required=False
        ))
    
    def run_all_checks(self) -> Dict[str, Any]:
        """Run all security checks and return results"""
        results = {
            "timestamp": None,
            "summary": {
                "total": len(self.items),
                "pass": 0,
                "fail": 0,
                "warning": 0,
                "n/a": 0
            },
            "categories": {},
            "items": []
        }
        
        from datetime import datetime
        results["timestamp"] = datetime.utcnow().isoformat()
        
        for item in self.items:
            item.run_check()
            
            # Update summary
            status_key = item.status.value
            results["summary"][status_key] = results["summary"].get(status_key, 0) + 1
            
            # Group by category
            if item.category not in results["categories"]:
                results["categories"][item.category] = {
                    "pass": 0,
                    "fail": 0,
                    "warning": 0,
                    "n/a": 0
                }
            results["categories"][item.category][status_key] += 1
            
            # Add item result
            results["items"].append({
                "category": item.category,
                "item": item.item,
                "description": item.description,
                "status": item.status.value,
                "required": item.required,
                "details": item.details
            })
        
        return results
    
    def get_failed_required_checks(self) -> List[SecurityChecklistItem]:
        """Get list of failed required checks"""
        return [
            item for item in self.items
            if item.required and item.status == ChecklistStatus.FAIL
        ]
    
    def is_compliant(self) -> bool:
        """Check if all required security checks pass"""
        failed_required = self.get_failed_required_checks()
        return len(failed_required) == 0


# Global checklist instance
security_checklist = SecurityChecklist()


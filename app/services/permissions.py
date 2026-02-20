"""Permission system for role-based access control"""
from enum import Enum
from typing import List

from app.models.user import User, UserRole


class Permission(str, Enum):
    """Available permissions"""

    # Donation permissions
    CREATE_DONATION = "create_donation"
    VIEW_DONATION = "view_donation"
    UPDATE_DONATION = "update_donation"
    DELETE_DONATION = "delete_donation"
    
    # Receipt permissions
    UPLOAD_RECEIPT = "upload_receipt"
    VIEW_RECEIPT = "view_receipt"
    VALIDATE_RECEIPT = "validate_receipt"
    
    # Donor permissions
    CREATE_DONOR = "create_donor"
    VIEW_DONOR = "view_donor"
    UPDATE_DONOR = "update_donor"
    
    # Report permissions
    GENERATE_REPORT = "generate_report"
    VIEW_REPORT = "view_report"
    DOWNLOAD_REPORT = "download_report"
    
    # Dashboard permissions
    VIEW_DASHBOARD = "view_dashboard"
    
    # Bank import permissions
    IMPORT_BANK = "import_bank"
    VIEW_BANK_TRANSACTIONS = "view_bank_transactions"
    
    # Reconciliation permissions
    VIEW_RECONCILIATION = "view_reconciliation"
    RUN_RECONCILIATION = "run_reconciliation"
    
    # Category permissions
    MANAGE_CATEGORIES = "manage_categories"
    
    # User management permissions
    MANAGE_USERS = "manage_users"
    MANAGE_STAFF = "manage_staff"
    MANAGE_VOLUNTEERS = "manage_volunteers"
    
    # Volunteer specific
    VIEW_OWN_DONATIONS = "view_own_donations"
    DOWNLOAD_OWN_REPORT = "download_own_report"
    UPDATE_OWN_PROFILE = "update_own_profile"


# Role-based permission mappings
ROLE_PERMISSIONS = {
    UserRole.ADMIN.value: [
        # Admin has all permissions
        Permission.CREATE_DONATION,
        Permission.VIEW_DONATION,
        Permission.UPDATE_DONATION,
        Permission.DELETE_DONATION,
        Permission.UPLOAD_RECEIPT,
        Permission.VIEW_RECEIPT,
        Permission.VALIDATE_RECEIPT,
        Permission.CREATE_DONOR,
        Permission.VIEW_DONOR,
        Permission.UPDATE_DONOR,
        Permission.GENERATE_REPORT,
        Permission.VIEW_REPORT,
        Permission.DOWNLOAD_REPORT,
        Permission.VIEW_DASHBOARD,
        Permission.IMPORT_BANK,
        Permission.VIEW_BANK_TRANSACTIONS,
        Permission.VIEW_RECONCILIATION,
        Permission.RUN_RECONCILIATION,
        Permission.MANAGE_CATEGORIES,
        Permission.MANAGE_USERS,
        Permission.MANAGE_STAFF,
        Permission.MANAGE_VOLUNTEERS,
    ],
    UserRole.STAFF.value: [
        # Staff permissions (configurable, defaults shown)
        Permission.CREATE_DONATION,
        Permission.VIEW_DONATION,
        Permission.UPDATE_DONATION,
        Permission.UPLOAD_RECEIPT,
        Permission.VIEW_RECEIPT,
        Permission.VALIDATE_RECEIPT,
        Permission.CREATE_DONOR,
        Permission.VIEW_DONOR,
        Permission.UPDATE_DONOR,
        Permission.VIEW_REPORT,
        Permission.DOWNLOAD_REPORT,
        Permission.VIEW_DASHBOARD,
        Permission.VIEW_BANK_TRANSACTIONS,
        Permission.VIEW_RECONCILIATION,
    ],
    UserRole.VOLUNTEER.value: [
        # Volunteer permissions
        Permission.CREATE_DONATION,  # Can create donations for donors
        Permission.VIEW_OWN_DONATIONS,  # Can view donations they created
        Permission.DOWNLOAD_OWN_REPORT,  # Can download their own report
        Permission.UPDATE_OWN_PROFILE,  # Can update their own profile
        Permission.VIEW_DONOR,  # Can view donor info
    ],
}


def has_permission(user: User, permission: Permission) -> bool:
    """Check if user has a specific permission"""
    user_permissions = ROLE_PERMISSIONS.get(user.role, [])
    return permission in user_permissions


def get_user_permissions(user: User) -> List[Permission]:
    """Get all permissions for a user"""
    return ROLE_PERMISSIONS.get(user.role, [])


def require_permission(permission: Permission):
    """Decorator to require a specific permission"""
    from fastapi import Depends, HTTPException, status
    from app.services.auth_service import get_current_user

    async def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        if not has_permission(current_user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission.value}",
            )
        return current_user

    return permission_checker

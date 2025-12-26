"""
Database backup and restore utilities for Mablex Store.
Provides comprehensive backup and restore functionality with proper
foreign key handling for both PostgreSQL and SQLite.
"""

import json
import os
import re
from datetime import datetime
from django.core import serializers
from django.apps import apps
from django.conf import settings
from django.db import transaction, connection
import logging

logger = logging.getLogger(__name__)


class BackupManager:
    """Manage database backups and restores."""
    
    # Models to backup (in dependency order - parents before children)
    BACKUP_MODELS = [
        # 1. User model first (no dependencies)
        'accounts.User',
        
        # 2. Shop core models (no user dependencies)
        'shop.Category',
        'shop.Brand',
        'shop.DeliveryZone',
        'shop.SEOContent',
        'dashboard.SiteSettings',
        
        # 3. Products (depend on Category, Brand)
        'shop.Product',
        'shop.ProductImage',
        'shop.ProductVariation',
        
        # 4. User-related shop models (depend on User and Product)
        'shop.Review',
        'shop.Coupon',
        'shop.Banner',
        'shop.Promotion',
        'shop.Advert',
        'shop.HomepageSection',
        
        # 5. Account models (depend on User)
        'accounts.Address',
        'accounts.Notification',
        'accounts.Wishlist',
        
        # 6. Cart (depends on User and Product)
        'cart.Cart',
        'cart.CartItem',
        
        # 7. Orders (depend on User, Product, Address)
        'orders.Order',
        'orders.OrderItem',
        'orders.OrderStatusHistory',
        'orders.PaystackTransaction',
    ]
    
    # Model name mapping for backward compatibility
    MODEL_ALIASES = {
        'auth.User': 'accounts.User',
        'auth.user': 'accounts.user',
    }
    
    @classmethod
    def _is_sqlite(cls):
        """Check if using SQLite."""
        return 'sqlite' in settings.DATABASES['default'].get('ENGINE', '')
    
    @classmethod
    def _disable_foreign_keys(cls):
        """Disable foreign key checks (SQLite only)."""
        if cls._is_sqlite():
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys = OFF;")
            logger.info("Foreign key checks disabled (SQLite)")
    
    @classmethod
    def _enable_foreign_keys(cls):
        """Re-enable foreign key checks (SQLite only)."""
        if cls._is_sqlite():
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys = ON;")
            logger.info("Foreign key checks enabled (SQLite)")
    
    @classmethod
    def _clear_all_tables(cls):
        """
        Clear all tables in strict reverse dependency order.
        For PostgreSQL without superuser, we delete in proper order to respect FK constraints.
        """
        cleared = 0
        
        # Extended list with ALL related tables in strict reverse dependency order
        # This ensures children are deleted before parents
        delete_order = [
            # 1. Delete everything that references orders first
            'orders.PaystackTransaction',
            'orders.OrderStatusHistory',
            'orders.OrderItem',
            'orders.Order',
            
            # 2. Delete cart items
            'cart.CartItem',
            'cart.Cart',
            
            # 3. Delete account-related (references User)
            'accounts.Wishlist',
            'accounts.Notification', 
            'accounts.Address',
            
            # 4. Delete shop items that reference User/Product
            'shop.HomepageSection',
            'shop.Advert',
            'shop.Promotion',
            'shop.Banner',
            'shop.Coupon',
            'shop.Review',  # References both User and Product
            
            # 5. Delete products and variations
            'shop.ProductVariation',
            'shop.ProductImage',
            'shop.Product',
            
            # 6. Delete standalone shop models
            'dashboard.SiteSettings',
            'shop.SEOContent',
            'shop.DeliveryZone',
            'shop.Brand',
            'shop.Category',
            
            # 7. Delete users LAST (everything depends on this)
            'accounts.User',
        ]
        
        for model_path in delete_order:
            try:
                app_label, model_name = model_path.split('.')
                model = apps.get_model(app_label, model_name)
                count = model.objects.count()
                
                if count > 0:
                    # Use Django ORM delete - respects FK order
                    model.objects.all().delete()
                    cleared += count
                    logger.info(f"Deleted {count} {model_path} objects")
                    
            except Exception as e:
                logger.warning(f"Error clearing {model_path}: {str(e)}")
        
        return cleared
    
    @classmethod
    def _convert_model_references(cls, json_str):
        """Convert old model references (auth.user) to new ones (accounts.user)."""
        # Replace model references in serialized JSON
        json_str = json_str.replace('"model": "auth.user"', '"model": "accounts.user"')
        json_str = json_str.replace('"auth.user"', '"accounts.user"')
        return json_str
    
    @classmethod
    def create_backup(cls, backup_name=None):
        """Create a full database backup."""
        if not backup_name:
            backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        backup_data = {
            'metadata': {
                'backup_name': backup_name,
                'created_at': datetime.now().isoformat(),
                'version': '2.0',  # New version with accounts.User
                'site_name': 'Mablex Store',
            },
            'data': {}
        }
        
        total_objects = 0
        
        for model_path in cls.BACKUP_MODELS:
            try:
                app_label, model_name = model_path.split('.')
                model = apps.get_model(app_label, model_name)
                queryset = model.objects.all()
                count = queryset.count()
                
                if count > 0:
                    serialized_data = serializers.serialize('json', queryset)
                    backup_data['data'][model_path] = json.loads(serialized_data)
                    total_objects += count
                    logger.info(f"Backed up {count} {model_path} objects")
                    
            except Exception as e:
                logger.error(f"Error backing up {model_path}: {str(e)}")
                backup_data['data'][model_path] = {'error': str(e)}
        
        backup_data['metadata']['total_objects'] = total_objects
        backup_data['metadata']['models_count'] = len([
            k for k in backup_data['data'].keys() 
            if not isinstance(backup_data['data'][k], dict) or 'error' not in backup_data['data'][k]
        ])
        
        return backup_data
    
    @classmethod
    def save_backup_to_file(cls, backup_data, filename=None):
        """Save backup data to a JSON file."""
        if not filename:
            filename = f"{backup_data['metadata']['backup_name']}.json"
        
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        
        filepath = os.path.join(backup_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Backup saved to {filepath}")
        return filepath
    
    @classmethod
    def list_backups(cls):
        """List all available backups."""
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        
        if not os.path.exists(backup_dir):
            return []
        
        backups = []
        for filename in os.listdir(backup_dir):
            if filename.endswith('.json'):
                filepath = os.path.join(backup_dir, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        backups.append({
                            'filename': filename,
                            'filepath': filepath,
                            'metadata': data.get('metadata', {}),
                            'size': os.path.getsize(filepath),
                            'created': datetime.fromisoformat(data['metadata']['created_at']) 
                                       if 'metadata' in data and 'created_at' in data['metadata'] 
                                       else None,
                        })
                except Exception as e:
                    logger.error(f"Error reading backup {filename}: {str(e)}")
        
        backups.sort(key=lambda x: x['created'] if x['created'] else datetime.min, reverse=True)
        return backups
    
    @classmethod
    def restore_backup(cls, filepath, clear_existing=False):
        """
        Restore database from a backup file.
        
        This method:
        1. Disables foreign key constraints
        2. Clears all tables (if requested)
        3. Restores data in correct order
        4. Re-enables foreign key constraints
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                raw_content = f.read()
        except Exception as e:
            raise ValueError(f"Error reading backup file: {str(e)}")
        
        # Convert old model references to new ones
        raw_content = cls._convert_model_references(raw_content)
        
        try:
            backup_data = json.loads(raw_content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid backup file format: {str(e)}")
        
        if 'data' not in backup_data:
            raise ValueError("Invalid backup file: missing 'data' section")
        
        stats = {
            'total_restored': 0,
            'errors': [],
            'models_restored': 0,
            'skipped': 0,
            'cleared': 0,
        }
        
        try:
            # Step 1: Disable foreign key checks
            cls._disable_foreign_keys()
            
            # Step 2: Clear all tables if requested
            if clear_existing:
                logger.info("Clearing all existing data...")
                stats['cleared'] = cls._clear_all_tables()
            
            # Step 3: Normalize backup data keys
            normalized_data = {}
            for key, value in backup_data.get('data', {}).items():
                normalized_key = cls.MODEL_ALIASES.get(key, key)
                normalized_data[normalized_key] = value
            
            # Step 4: Restore data in correct order
            for model_path in cls.BACKUP_MODELS:
                if model_path not in normalized_data:
                    continue
                
                model_data = normalized_data[model_path]
                
                # Skip if error or empty
                if isinstance(model_data, dict) and 'error' in model_data:
                    stats['skipped'] += 1
                    continue
                
                if not model_data:
                    stats['skipped'] += 1
                    continue
                
                try:
                    # Convert model references in the data
                    model_json = json.dumps(model_data)
                    model_json = cls._convert_model_references(model_json)
                    
                    # Deserialize and save
                    restored_count = 0
                    for obj_data in serializers.deserialize('json', model_json):
                        try:
                            # Use raw save to bypass signals and validation
                            obj_data.save(raw=True)
                            restored_count += 1
                            stats['total_restored'] += 1
                        except TypeError:
                            # If raw=True not supported, try normal save
                            try:
                                obj_data.save()
                                restored_count += 1
                                stats['total_restored'] += 1
                            except Exception as obj_error:
                                logger.warning(f"Skipping object in {model_path}: {str(obj_error)}")
                        except Exception as obj_error:
                            logger.warning(f"Skipping object in {model_path}: {str(obj_error)}")
                    
                    if restored_count > 0:
                        stats['models_restored'] += 1
                        logger.info(f"Restored {restored_count} {model_path} objects")
                    
                except Exception as e:
                    error_msg = f"Error restoring {model_path}: {str(e)}"
                    logger.error(error_msg)
                    stats['errors'].append(error_msg)
            
        finally:
            # Step 5: Always re-enable foreign key checks
            cls._enable_foreign_keys()
        
        return stats
    
    @classmethod
    def delete_backup(cls, filename):
        """Delete a backup file."""
        backup_dir = os.path.join(settings.BASE_DIR, 'backups')
        filepath = os.path.join(backup_dir, filename)
        
        if os.path.exists(filepath):
            os.remove(filepath)
            logger.info(f"Deleted backup {filename}")
            return True
        return False
    
    @classmethod
    def get_backup_stats(cls):
        """Get statistics about backups."""
        backups = cls.list_backups()
        total_size = sum(b['size'] for b in backups)
        
        return {
            'total_backups': len(backups),
            'total_size': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'latest_backup': backups[0] if backups else None,
        }

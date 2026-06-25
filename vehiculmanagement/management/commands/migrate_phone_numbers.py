# vehiculmanagement/management/commands/migrate_phone_numbers.py
"""
Script pour migrer les numéros de téléphone des utilisateurs existants.
Commande: python manage.py migrate_phone_numbers
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
import re

User = get_user_model()

class Command(BaseCommand):
    help = 'Migre les numéros de téléphone des utilisateurs existants'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulation sans modification de la base de données'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force la migration même si des numéros existent déjà'
        )
        parser.add_argument(
            '--prefix',
            type=str,
            default='+237',
            help='Préfixe du numéro de téléphone (par défaut: +237)'
        )
    
    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        force = options.get('force', False)
        prefix = options.get('prefix', '+237')
        
        self.stdout.write(self.style.WARNING('🔄 Migration des numéros de téléphone...'))
        self.stdout.write(f'📋 Mode: {"SIMULATION" if dry_run else "EXÉCUTION"}')
        self.stdout.write(f'📞 Préfixe: {prefix}\n')
        
        users = User.objects.all()
        total = users.count()
        updated = 0
        skipped = 0
        errors = []
        
        self.stdout.write(f'👥 Utilisateurs trouvés: {total}\n')
        
        # ✅ Vérifier les doublons existants
        existing_phones = User.objects.exclude(phone='').values_list('phone', flat=True)
        if existing_phones:
            self.stdout.write(self.style.WARNING(f'⚠️ {len(existing_phones)} utilisateurs ont déjà un numéro de téléphone'))
            if not force:
                self.stdout.write(self.style.ERROR('❌ Utilisez --force pour forcer la migration'))
                return
        
        with transaction.atomic():
            for index, user in enumerate(users, 1):
                try:
                    # ✅ Vérifier si l'utilisateur a déjà un numéro
                    if user.phone and not force:
                        self.stdout.write(f'⏭️  {index}/{total} - {user.username} (déjà migré)')
                        skipped += 1
                        continue
                    
                    # ✅ Générer un numéro unique
                    phone = self.generate_unique_phone(user, prefix)
                    
                    if dry_run:
                        self.stdout.write(f'🔍 {index}/{total} - {user.username}: {phone} (SIMULATION)')
                        updated += 1
                    else:
                        # ✅ Mettre à jour l'utilisateur
                        user.phone = phone
                        user.save()
                        updated += 1
                        self.stdout.write(self.style.SUCCESS(f'✅ {index}/{total} - {user.username}: {phone}'))
                        
                except Exception as e:
                    error_msg = f'❌ Erreur pour {user.username}: {str(e)}'
                    errors.append(error_msg)
                    self.stdout.write(self.style.ERROR(error_msg))
        
        # ✅ Résumé
        self.stdout.write('\n' + '='*50)
        self.stdout.write('📊 RÉSUMÉ DE LA MIGRATION')
        self.stdout.write('='*50)
        self.stdout.write(f'👥 Total utilisateurs: {total}')
        self.stdout.write(f'✅ Mis à jour: {updated}')
        self.stdout.write(f'⏭️  Ignorés: {skipped}')
        self.stdout.write(f'❌ Erreurs: {len(errors)}')
        
        if errors:
            self.stdout.write('\n❌ Détail des erreurs:')
            for error in errors:
                self.stdout.write(self.style.ERROR(f'  - {error}'))
        
        if dry_run:
            self.stdout.write(self.style.WARNING('\n⚠️  Mode SIMULATION - Aucune modification effectuée'))
            self.stdout.write(self.style.WARNING('⚠️  Supprimez --dry-run pour appliquer les changements'))
        
        self.stdout.write(self.style.SUCCESS('\n✅ Migration terminée !'))
    
    def generate_unique_phone(self, user, prefix):
        """
        Génère un numéro de téléphone unique basé sur l'ID de l'utilisateur
        """
        # ✅ Format: +237 + 8 chiffres (base sur l'ID)
        base_number = 10000000 + user.id
        phone = f"{prefix}{base_number}"
        
        # ✅ Vérifier l'unicité
        if User.objects.filter(phone=phone).exclude(id=user.id).exists():
            # ✅ Si le numéro existe déjà, ajouter un suffixe aléatoire
            import random
            suffix = random.randint(1, 99)
            phone = f"{prefix}{base_number}{suffix:02d}"
            
            # ✅ Vérifier à nouveau
            while User.objects.filter(phone=phone).exclude(id=user.id).exists():
                suffix = random.randint(1, 999)
                phone = f"{prefix}{base_number}{suffix:03d}"
        
        return phone
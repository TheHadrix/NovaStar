from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from decimal import Decimal
import random
from datetime import timedelta
from django.utils.text import slugify
from faker import Faker

fake = Faker()
from apps.accounts.models import User, Address
from apps.catalog.models import Category, Product, ProductImage, ProductReview
from apps.orders.models import Order, OrderItem, PaymentAttempt
from apps.supportdesk.models import SupportTicket, TicketReply


class Command(BaseCommand):
    help = 'تولید داده‌های تست واقع‌گرایانه برای فروشگاه آنلاین'

    def handle(self, *args, **options):
        self.stdout.write('شروع تولید داده‌های تست...\n')

        # پاک کردن داده‌های قبلی (اختیاری)
        self.stdout.write('پاک کردن داده‌های قبلی...')
        TicketReply.objects.all().delete()
        SupportTicket.objects.all().delete()
        PaymentAttempt.objects.all().delete()
        OrderItem.objects.all().delete()
        Order.objects.all().delete()
        ProductReview.objects.all().delete()
        ProductImage.objects.all().delete()
        Product.objects.all().delete()
        Category.objects.all().delete()
        Address.objects.all().delete()
        User.objects.all().delete()

        # ۱. ایجاد کاربران
        self.stdout.write('ایجاد کاربران...')
        users = self.create_users(10)

        # ۲. ایجاد دسته‌بندی‌ها
        self.stdout.write('ایجاد دسته‌بندی‌ها...')
        categories = self.create_categories(5)

        # ۳. ایجاد محصولات
        self.stdout.write('ایجاد محصولات...')
        products = self.create_products(30, categories)

        # ۴. ایجاد تصاویر محصولات
        self.stdout.write('ایجاد تصاویر محصولات...')
        self.create_product_images()

        # ۵. ایجاد نظرات
        self.stdout.write('ایجاد نظرات...')
        self.create_reviews(products, users)

        # ۶. ایجاد آدرس‌ها
        self.stdout.write('ایجاد آدرس‌ها...')
        addresses = self.create_addresses(users)

        # ۷. ایجاد سفارشات
        self.stdout.write('ایجاد سفارشات...')
        orders = self.create_orders(15, users, addresses)

        # ۸. ایجاد آیتم‌های سفارش
        self.stdout.write('ایجاد آیتم‌های سفارش...')
        self.create_order_items(orders, products)

        # ۹. ایجاد پرداخت‌ها
        self.stdout.write('ایجاد پرداخت‌ها...')
        self.create_payments()

        # ۱۰. ایجاد تیکت‌ها
        self.stdout.write('ایجاد تیکت‌های پشتیبانی...')
        tickets = self.create_tickets()

        # ۱۱. ایجاد پیام‌های تیکت
        self.stdout.write('ایجاد پیام‌های تیکت...')
        self.create_ticket_messages()

        self.stdout.write(self.style.SUCCESS('\n✓ تولید داده‌های تست با موفقیت انجام شد!'))

    def create_users(self, count):
        first_names = ['علی', 'محمد', 'حسین', 'رضا', 'مهدی', 'فاطمه', 'زهرا', 'مریم', 'سارا', 'نرگس']
        last_names = ['احمدی', 'محمدی', 'رضایی', 'حسینی', 'کریمی', 'نوری', 'صادقی', 'موسوی', 'علوی', 'جعفری']

        users = []
        for i in range(count):
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            username = f"{first_name}_{last_name}_{i}"
            email = f"{username}@example.com"

            user = User.objects.create(
                username=username,
                email=email,
                password=make_password('password123'),
                first_name=first_name,
                last_name=last_name,
                phone=f"09{random.randint(100000000, 999999999)}",
                is_active=True,
                is_staff=random.choice([True, False]) if i > 0 else False,
                date_joined=timezone.now() - timedelta(days=random.randint(1, 365))
            )
            users.append(user)

        # یک ادمین
        admin = User.objects.create(
            username='admin',
            email='admin@example.com',
            password=make_password('admin123'),
            first_name='مدیر',
            last_name='سیستم',
            phone='09123456789',
            is_active=True,
            is_staff=True,
            is_superuser=True
        )
        users.append(admin)

        return users

    def create_categories(self, count):
        categories = []

        # دسته‌بندی‌های اصلی
        # main_categories = [
        #     ('Electronics', 'Laptops, mobiles, tablets, and accessories', [
        #         ('Mobile Phones & Tablets', 'Smartphones and tablets'),
        #         ('Laptops & Computers', 'Laptops, computers, and accessories'),
        #     ]),
        #     ('Clothing & Fashion', 'Clothes, shoes, and accessories', [
        #         ('Men\'s Clothing', 'Shirts, pants, and t-shirts'),
        #         ('Women\'s Clothing', 'Mantles, pants, and tunics'),
        #     ]),
        #     ('Books & Stationery', 'Books, notebooks, and stationery', [
        #         ('Books', 'Persian and foreign books'),
        #         ('Stationery', 'Notebooks, pens, and pencils'),
        #     ]),
        #     ('Home & Kitchen', 'Household and kitchen appliances', [
        #         ('Kitchenware', 'Pots, pans, and utensils'),
        #         ('Decoration', 'Paintings, vases, and decorative items'),
        #     ]),
        #     ('Sports & Entertainment', 'Sports equipment and entertainment', [
        #         ('Sports Equipment', 'Balls, dumbbells, and sports gear'),
        #         ('Games & Entertainment', 'Board games and entertainment'),
        #     ]),
        # ]
        main_categories = [
            ('لوازم الکترونیکی', 'لپ‌تاپ، موبایل، تبلت و لوازم جانبی', [
                ('موبایل و تبلت', 'گوشی هوشمند و تبلت'),
                ('لپ‌تاپ و کامپیوتر', 'لپ‌تاپ، کامپیوتر و لوازم جانبی'),
            ]),
            ('پوشاک و مد', 'لباس، کفش و اکسسوری', [
                ('لباس مردانه', 'پیراهن، شلوار و تی‌شرت'),
                ('لباس زنانه', 'مانتو، شلوار و تونیک'),
            ]),
            ('کتاب و لوازم تحریر', 'کتاب، دفتر و لوازم تحریر', [
                ('کتاب', 'کتاب‌های فارسی و خارجی'),
                ('لوازم تحریر', 'دفتر، خودکار و مداد'),
            ]),
            ('خانه و آشپزخانه', 'لوازم خانگی و آشپزخانه', [
                ('لوازم آشپزخانه', 'قابلمه، ماهیتابه و ظروف'),
                ('دکوراسیون', 'تابلو، گلدان و وسایل تزئینی'),
            ]),
            ('ورزش و سرگرمی', 'لوازم ورزشی و سرگرمی', [
                ('لوازم ورزشی', 'توپ، دمبل و وسایل ورزشی'),
                ('بازی و سرگرمی', 'بازی‌های فکری و سرگرمی'),
            ]),
        ]

        created_count = 0
        for main_name, main_desc, subcats in main_categories:
            if created_count >= count:
                break

            # ایجاد دسته اصلی
            main_cat = Category.objects.create(
                name=main_name,
                description=main_desc,
                parent=None
            )
            categories.append(main_cat)
            created_count += 1

            # ایجاد زیردسته‌ها
            for sub_name, sub_desc in subcats:
                if created_count >= count:
                    break
                sub_cat = Category.objects.create(
                    name=sub_name,
                    description=sub_desc,
                    slug=slugify(sub_name, allow_unicode=True),
                    parent=main_cat
                )
                categories.append(sub_cat)
                created_count += 1

        self.stdout.write(self.style.SUCCESS(f'✓ {len(categories)} دسته‌بندی ایجاد شد'))
        return categories

    def create_products(self, count, categories):
        product_templates = [
            ('لپ‌تاپ ایسوس', 'لپ‌تاپ قدرتمند با پردازنده Intel Core i7', 25000000, 35000000),
            ('گوشی سامسونگ', 'گوشی هوشمند با صفحه نمایش AMOLED', 8000000, 15000000),
            ('هدفون بلوتوثی', 'هدفون بی‌سیم با کیفیت صدای عالی', 500000, 2000000),
            ('ماوس گیمینگ', 'ماوس حرفه‌ای برای بازی', 300000, 1500000),
            ('کیبورد مکانیکال', 'کیبورد مکانیکال با نور پس‌زمینه RGB', 800000, 3000000),
            ('مانیتور ال‌جی', 'مانیتور 27 اینچ با رزولوشن 4K', 5000000, 12000000),
            ('تبلت اپل', 'تبلت iPad با قلم Apple Pencil', 15000000, 25000000),
            ('شارژر فست', 'شارژر سریع 65 وات', 200000, 500000),
            ('پاوربانک', 'پاوربانک 20000 میلی‌آمپر', 400000, 1000000),
            ('کاور گوشی', 'کاور محافظ ضد ضربه', 50000, 300000),
        ]

        products = []
        for i in range(count):
            template = random.choice(product_templates)
            name = f"{template[0]} مدل {i + 1}"

            product = Product.objects.create(
                name=name,
                slug=f"product-{i}",
                description=f"{template[1]}. این محصول با کیفیت بالا و گارانتی معتبر ارائه می‌شود.",
                price=Decimal(random.randint(template[2], template[3])),
                sku=str(i),
                image=f'products/{i}.jpg',
                category=random.choice(categories),
                created_at=timezone.now() - timedelta(days=random.randint(1, 180))
            )
            products.append(product)

        return products

    def create_product_images(self):
        """ایجاد تصاویر محصولات"""
        print("ایجاد تصاویر محصولات...")
        products = Product.objects.all()
        image_counter = 1

        for product in products:
            num_images = random.randint(1, 3)
            for _ in range(num_images):
                ProductImage.objects.create(
                    product=product,
                    image=f'products/gallery/{image_counter}.jpg',
                    alt_text=f'تصویر {product.name}'
                )
                image_counter += 1

    def create_reviews(self, products, users):
        review_texts = [
            'محصول عالی، کاملا راضی هستم',
            'کیفیت خوبی داره ولی قیمتش کمی بالاست',
            'پیشنهاد می‌کنم حتما بخرید',
            'متاسفانه انتظارم رو برآورده نکرد',
            'خیلی خوب بود، ارزش خرید داره',
            'کیفیت متوسط، قیمت مناسب',
            'عالی بود، به موقع رسید',
            'محصول خوبیه اما بسته‌بندی ضعیف بود'
        ]

        # 40% محصولات نظر دارند
        reviewed_products = random.sample(products, int(len(products) * 0.4))

        for product in reviewed_products:
            # هر محصول 1 تا 5 نظر
            for _ in range(random.randint(1, 5)):
                user = random.choice(users)
                if ProductReview.objects.filter(product=product, user=user).exists():
                    continue  # رد شدن و ادامه به نظر بعدی
                ProductReview.objects.create(
                    product=product,
                    user=user,
                    rating=random.randint(1, 5),
                    comment=random.choice(review_texts),
                    created_at=timezone.now() - timedelta(days=random.randint(1, 90))
                )

    def create_addresses(self, users):
        cities = ['تهران', 'مشهد', 'اصفهان', 'شیراز', 'تبریز', 'کرج', 'اهواز', 'قم']
        streets = ['خیابان ولیعصر', 'خیابان آزادی', 'خیابان انقلاب', 'خیابان شریعتی', 'خیابان مطهری']

        addresses = []
        for user in users[:8]:  # فقط برای 8 کاربر اول
            for _ in range(random.randint(1, 2)):
                address = Address.objects.create(
                    user=user,
                    full_name=f"{user.first_name} {user.last_name}",
                    phone=user.phone,
                    city=random.choice(cities),
                    postal_code=f"{random.randint(1000000000, 9999999999)}",
                    is_default=(_ == 0)
                )
                addresses.append(address)

        return addresses

    def create_orders(self, count, users, addresses):
        statuses = ['pending', 'processing', 'shipped', 'delivered', 'cancelled']

        orders = []
        for i in range(count):
            user = random.choice(users[:8])
            user_addresses = [a for a in addresses if a.user == user]

            if not user_addresses:
                continue

            status = random.choice(statuses)
            created_date = timezone.now() - timedelta(days=random.randint(1, 60))

            order = Order.objects.create(
                user=user,
                # address=random.choice(user_addresses),
                status=status,
                # total_price=Decimal('0'),  # بعدا محاسبه می‌شه
                created_at=created_date,
                updated_at=created_date + timedelta(days=random.randint(0, 5))
            )
            orders.append(order)

        return orders

    def create_order_items(self, orders, products):
        for order in orders:
            # هر سفارش 1 تا 5 محصول
            order_products = random.sample(products, random.randint(1, min(5, len(products))))
            total = Decimal('0')

            for product in order_products:
                quantity = random.randint(1, 3)
                price = product.price

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    unit_price=price
                )

                total += price * quantity

            order.total_price = total
            order.save()

    def create_payments(self):
        """ایجاد پرداخت‌ها"""
        print("ایجاد پرداخت‌ها...")

        orders = Order.objects.filter(status__in=['paid', 'shipped', 'delivered'])

        for order in orders:
            PaymentAttempt.objects.create(
                order=order,
                amount=order.total_amount,
                status='success',
                gateway='زرین‌پال'
            )

        print(f"✓ {PaymentAttempt.objects.count()} پرداخت ایجاد شد")

    def create_tickets(self):
        """ایجاد تیکت‌های پشتیبانی"""
        print("ایجاد تیکت‌های پشتیبانی...")

        users = User.objects.filter(is_staff=False)
        staff_users = User.objects.filter(is_staff=True)

        subjects = [
            'مشکل در پرداخت',
            'سوال درباره محصول',
            'تاخیر در ارسال',
            'درخواست مرجوعی',
            'مشکل در ورود به حساب',
            'سوال درباره گارانتی',
            'درخواست تغییر آدرس',
            'مشکل در کد تخفیف'
        ]

        for i in range(8):
            SupportTicket.objects.create(
                user=random.choice(users),
                subject=random.choice(subjects),
                message=f'سلام، {fake.text()}',
                status=random.choice(['open', 'in_progress', 'resolved', 'closed']),
                priority=random.choice(['low', 'medium', 'high']),
                assigned_to=random.choice(staff_users) if random.choice([True, False]) else None
            )

        print(f"✓ {SupportTicket.objects.count()} تیکت ایجاد شد")

    def create_ticket_messages(self):
        """ایجاد پیام‌های تیکت"""
        print("ایجاد پیام‌های تیکت...")

        tickets = SupportTicket.objects.all()

        for ticket in tickets:
            # پاسخ کاربر
            TicketReply.objects.create(
                ticket=ticket,
                author=ticket.user,
                message=fake.text()
            )

            # پاسخ پشتیبانی
            if ticket.assigned_to:
                TicketReply.objects.create(
                    ticket=ticket,
                    author=ticket.assigned_to,
                    message=fake.text()
                )

        print(f"✓ {TicketReply.objects.count()} پیام تیکت ایجاد شد")

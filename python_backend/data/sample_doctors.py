from datetime import datetime
from models import Doctor
from loguru import logger

def create_sample_doctors():
    """Create sample doctors in the database"""
    
    doctors_data = [
        {
            'name': 'Dr. Sarah Johnson',
            'specialization': 'Cardiology',
            'qualifications': ['MBBS', 'MD Cardiology', 'Fellowship in Interventional Cardiology'],
            'phone': '+91-9876543210',
            'email': 'sarah.johnson@healthcare.com',
            'clinic_name': 'Heart Care Center',
            'address': '123 Medical Plaza, Sector 15',
            'city': 'Mumbai',
            'state': 'Maharashtra',
            'pincode': '400001',
            'experience_years': 15,
            'consultation_fee': 1500.0,
            'languages': ['English', 'Hindi', 'Marathi'],
            'available_days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
            'consultation_hours': '9:00 AM - 5:00 PM',
            'rating': 4.8,
            'total_reviews': 245,
            'is_verified': True
        },
        {
            'name': 'Dr. Rajesh Kumar',
            'specialization': 'General Medicine',
            'qualifications': ['MBBS', 'MD Internal Medicine'],
            'phone': '+91-9876543211',
            'email': 'rajesh.kumar@healthcare.com',
            'clinic_name': 'City General Hospital',
            'address': '456 Health Street, Central Area',
            'city': 'Delhi',
            'state': 'Delhi',
            'pincode': '110001',
            'experience_years': 12,
            'consultation_fee': 800.0,
            'languages': ['English', 'Hindi', 'Punjabi'],
            'available_days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
            'consultation_hours': '8:00 AM - 6:00 PM',
            'rating': 4.6,
            'total_reviews': 189,
            'is_verified': True
        },
        {
            'name': 'Dr. Priya Sharma',
            'specialization': 'Dermatology',
            'qualifications': ['MBBS', 'MD Dermatology', 'Fellowship in Cosmetic Dermatology'],
            'phone': '+91-9876543212',
            'email': 'priya.sharma@healthcare.com',
            'clinic_name': 'Skin & Beauty Clinic',
            'address': '789 Beauty Boulevard, Koramangala',
            'city': 'Bangalore',
            'state': 'Karnataka',
            'pincode': '560034',
            'experience_years': 10,
            'consultation_fee': 1200.0,
            'languages': ['English', 'Hindi', 'Kannada'],
            'available_days': ['Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
            'consultation_hours': '10:00 AM - 7:00 PM',
            'rating': 4.9,
            'total_reviews': 156,
            'is_verified': True
        },
        {
            'name': 'Dr. Amit Patel',
            'specialization': 'Orthopedics',
            'qualifications': ['MBBS', 'MS Orthopedics', 'Fellowship in Joint Replacement'],
            'phone': '+91-9876543213',
            'email': 'amit.patel@healthcare.com',
            'clinic_name': 'Bone & Joint Center',
            'address': '321 Orthopedic Lane, Satellite',
            'city': 'Ahmedabad',
            'state': 'Gujarat',
            'pincode': '380015',
            'experience_years': 18,
            'consultation_fee': 1000.0,
            'languages': ['English', 'Hindi', 'Gujarati'],
            'available_days': ['Monday', 'Wednesday', 'Friday', 'Saturday'],
            'consultation_hours': '9:00 AM - 4:00 PM',
            'rating': 4.7,
            'total_reviews': 203,
            'is_verified': True
        },
        {
            'name': 'Dr. Meera Reddy',
            'specialization': 'Pediatrics',
            'qualifications': ['MBBS', 'MD Pediatrics', 'Fellowship in Neonatology'],
            'phone': '+91-9876543214',
            'email': 'meera.reddy@healthcare.com',
            'clinic_name': 'Children\'s Health Center',
            'address': '654 Kids Care Road, Banjara Hills',
            'city': 'Hyderabad',
            'state': 'Telangana',
            'pincode': '500034',
            'experience_years': 14,
            'consultation_fee': 900.0,
            'languages': ['English', 'Hindi', 'Telugu'],
            'available_days': ['Monday', 'Tuesday', 'Thursday', 'Friday', 'Saturday'],
            'consultation_hours': '8:00 AM - 5:00 PM',
            'rating': 4.8,
            'total_reviews': 178,
            'is_verified': True
        },
        {
            'name': 'Dr. Vikram Singh',
            'specialization': 'Neurology',
            'qualifications': ['MBBS', 'MD Neurology', 'DM Neurology'],
            'phone': '+91-9876543215',
            'email': 'vikram.singh@healthcare.com',
            'clinic_name': 'Brain & Spine Institute',
            'address': '987 Neuro Complex, Civil Lines',
            'city': 'Jaipur',
            'state': 'Rajasthan',
            'pincode': '302006',
            'experience_years': 16,
            'consultation_fee': 1800.0,
            'languages': ['English', 'Hindi', 'Rajasthani'],
            'available_days': ['Monday', 'Tuesday', 'Wednesday', 'Friday'],
            'consultation_hours': '10:00 AM - 4:00 PM',
            'rating': 4.9,
            'total_reviews': 134,
            'is_verified': True
        },
        {
            'name': 'Dr. Anjali Gupta',
            'specialization': 'Gynecology',
            'qualifications': ['MBBS', 'MS Gynecology', 'Fellowship in Laparoscopic Surgery'],
            'phone': '+91-9876543216',
            'email': 'anjali.gupta@healthcare.com',
            'clinic_name': 'Women\'s Health Clinic',
            'address': '147 Women Care Avenue, Gomti Nagar',
            'city': 'Lucknow',
            'state': 'Uttar Pradesh',
            'pincode': '226010',
            'experience_years': 13,
            'consultation_fee': 1100.0,
            'languages': ['English', 'Hindi', 'Urdu'],
            'available_days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Saturday'],
            'consultation_hours': '9:00 AM - 6:00 PM',
            'rating': 4.7,
            'total_reviews': 167,
            'is_verified': True
        },
        {
            'name': 'Dr. Suresh Nair',
            'specialization': 'Gastroenterology',
            'qualifications': ['MBBS', 'MD Internal Medicine', 'DM Gastroenterology'],
            'phone': '+91-9876543217',
            'email': 'suresh.nair@healthcare.com',
            'clinic_name': 'Digestive Health Center',
            'address': '258 Gastro Lane, Marine Drive',
            'city': 'Kochi',
            'state': 'Kerala',
            'pincode': '682031',
            'experience_years': 11,
            'consultation_fee': 1300.0,
            'languages': ['English', 'Hindi', 'Malayalam'],
            'available_days': ['Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
            'consultation_hours': '9:00 AM - 5:00 PM',
            'rating': 4.6,
            'total_reviews': 142,
            'is_verified': True
        },
        {
            'name': 'Dr. Ravi Krishnan',
            'specialization': 'Psychiatry',
            'qualifications': ['MBBS', 'MD Psychiatry', 'Fellowship in Child Psychiatry'],
            'phone': '+91-9876543218',
            'email': 'ravi.krishnan@healthcare.com',
            'clinic_name': 'Mind Wellness Center',
            'address': '369 Mental Health Road, T. Nagar',
            'city': 'Chennai',
            'state': 'Tamil Nadu',
            'pincode': '600017',
            'experience_years': 9,
            'consultation_fee': 1400.0,
            'languages': ['English', 'Hindi', 'Tamil'],
            'available_days': ['Monday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
            'consultation_hours': '10:00 AM - 7:00 PM',
            'rating': 4.8,
            'total_reviews': 98,
            'is_verified': True
        },
        {
            'name': 'Dr. Kavita Joshi',
            'specialization': 'Ophthalmology',
            'qualifications': ['MBBS', 'MS Ophthalmology', 'Fellowship in Retinal Surgery'],
            'phone': '+91-9876543219',
            'email': 'kavita.joshi@healthcare.com',
            'clinic_name': 'Eye Care Specialists',
            'address': '741 Vision Street, Shivaji Nagar',
            'city': 'Pune',
            'state': 'Maharashtra',
            'pincode': '411005',
            'experience_years': 17,
            'consultation_fee': 1000.0,
            'languages': ['English', 'Hindi', 'Marathi'],
            'available_days': ['Monday', 'Tuesday', 'Thursday', 'Friday', 'Saturday'],
            'consultation_hours': '8:00 AM - 6:00 PM',
            'rating': 4.9,
            'total_reviews': 221,
            'is_verified': True
        }
    ]
    
    try:
        for doctor_data in doctors_data:
            # Check if doctor already exists
            existing = Doctor.objects(email=doctor_data['email']).first()
            if existing:
                logger.info(f"Doctor {doctor_data['name']} already exists, skipping...")
                continue
            
            # Create doctor
            doctor = Doctor(
                **doctor_data,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            doctor.save()
            logger.info(f"Created doctor: {doctor.name}")
        
        logger.info("Sample doctors created successfully")
        
    except Exception as e:
        logger.error(f"Error creating sample doctors: {e}")
        raise

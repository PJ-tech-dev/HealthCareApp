const mongoose = require('mongoose');
const Doctor = require('../models/doctor');

// Sample doctor data
const sampleDoctors = [
  {
    name: "Dr. Sarah Johnson",
    specialization: "Cardiology",
    qualifications: "MD, FACC, Fellowship in Interventional Cardiology",
    experience: 15,
    hospital: "City General Hospital",
    location: "New York, NY",
    phone: "(555) 123-4567",
    email: "sarah.johnson@citygeneral.com",
    consultationFee: 250,
    rating: 4.8,
    totalReviews: 127,
    availability: {
      monday: "9:00 AM - 5:00 PM",
      tuesday: "9:00 AM - 5:00 PM",
      wednesday: "9:00 AM - 5:00 PM",
      thursday: "9:00 AM - 5:00 PM",
      friday: "9:00 AM - 3:00 PM",
      saturday: "",
      sunday: ""
    },
    languages: ["English", "Spanish"],
    about: "Dr. Johnson is a board-certified cardiologist with over 15 years of experience in treating heart conditions. She specializes in interventional cardiology and has performed over 2,000 cardiac procedures.",
    profileImage: "https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&h=300&fit=crop&crop=face"
  },
  {
    name: "Dr. Michael Chen",
    specialization: "Neurology",
    qualifications: "MD, PhD, Board Certified Neurologist",
    experience: 12,
    hospital: "Metropolitan Medical Center",
    location: "Los Angeles, CA",
    phone: "(555) 234-5678",
    email: "michael.chen@metromedical.com",
    consultationFee: 300,
    rating: 4.9,
    totalReviews: 89,
    availability: {
      monday: "8:00 AM - 4:00 PM",
      tuesday: "8:00 AM - 4:00 PM",
      wednesday: "8:00 AM - 4:00 PM",
      thursday: "8:00 AM - 4:00 PM",
      friday: "8:00 AM - 2:00 PM",
      saturday: "9:00 AM - 1:00 PM",
      sunday: ""
    },
    languages: ["English", "Mandarin", "Cantonese"],
    about: "Dr. Chen is a renowned neurologist specializing in epilepsy, stroke, and neurodegenerative diseases. He has published over 50 research papers and is actively involved in clinical trials.",
    profileImage: "https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?w=300&h=300&fit=crop&crop=face"
  },
  {
    name: "Dr. Emily Rodriguez",
    specialization: "Pediatrics",
    qualifications: "MD, Board Certified Pediatrician",
    experience: 8,
    hospital: "Children's Healthcare Center",
    location: "Chicago, IL",
    phone: "(555) 345-6789",
    email: "emily.rodriguez@childrenshc.com",
    consultationFee: 180,
    rating: 4.7,
    totalReviews: 156,
    availability: {
      monday: "8:00 AM - 6:00 PM",
      tuesday: "8:00 AM - 6:00 PM",
      wednesday: "8:00 AM - 6:00 PM",
      thursday: "8:00 AM - 6:00 PM",
      friday: "8:00 AM - 5:00 PM",
      saturday: "9:00 AM - 2:00 PM",
      sunday: ""
    },
    languages: ["English", "Spanish"],
    about: "Dr. Rodriguez is passionate about providing comprehensive care for children from infancy through adolescence. She has special interests in developmental pediatrics and childhood nutrition.",
    profileImage: "https://images.unsplash.com/photo-1594824475317-d8b5b0b0b8b8?w=300&h=300&fit=crop&crop=face"
  },
  {
    name: "Dr. James Wilson",
    specialization: "Orthopedics",
    qualifications: "MD, Fellowship in Sports Medicine",
    experience: 20,
    hospital: "Sports Medicine Institute",
    location: "Miami, FL",
    phone: "(555) 456-7890",
    email: "james.wilson@sportsmed.com",
    consultationFee: 275,
    rating: 4.6,
    totalReviews: 203,
    availability: {
      monday: "7:00 AM - 5:00 PM",
      tuesday: "7:00 AM - 5:00 PM",
      wednesday: "7:00 AM - 5:00 PM",
      thursday: "7:00 AM - 5:00 PM",
      friday: "7:00 AM - 3:00 PM",
      saturday: "",
      sunday: ""
    },
    languages: ["English"],
    about: "Dr. Wilson is an orthopedic surgeon with extensive experience in sports medicine and joint replacement. He has worked with professional athletes and is known for his minimally invasive surgical techniques.",
    profileImage: "https://images.unsplash.com/photo-1582750433449-648ed127bb54?w=300&h=300&fit=crop&crop=face"
  },
  {
    name: "Dr. Lisa Thompson",
    specialization: "Dermatology",
    qualifications: "MD, Board Certified Dermatologist",
    experience: 10,
    hospital: "Skin Health Clinic",
    location: "Seattle, WA",
    phone: "(555) 567-8901",
    email: "lisa.thompson@skinhealthclinic.com",
    consultationFee: 200,
    rating: 4.5,
    totalReviews: 98,
    availability: {
      monday: "9:00 AM - 5:00 PM",
      tuesday: "9:00 AM - 5:00 PM",
      wednesday: "9:00 AM - 5:00 PM",
      thursday: "9:00 AM - 5:00 PM",
      friday: "9:00 AM - 4:00 PM",
      saturday: "10:00 AM - 2:00 PM",
      sunday: ""
    },
    languages: ["English", "French"],
    about: "Dr. Thompson specializes in medical and cosmetic dermatology. She is experienced in treating skin cancer, acne, eczema, and provides various cosmetic procedures including laser treatments.",
    profileImage: "https://images.unsplash.com/photo-1559839734-2b71ea197ec2?w=300&h=300&fit=crop&crop=face"
  },
  {
    name: "Dr. Robert Kumar",
    specialization: "Internal Medicine",
    qualifications: "MD, Board Certified Internal Medicine",
    experience: 18,
    hospital: "University Medical Center",
    location: "Boston, MA",
    phone: "(555) 678-9012",
    email: "robert.kumar@universitymed.com",
    consultationFee: 220,
    rating: 4.4,
    totalReviews: 174,
    availability: {
      monday: "8:00 AM - 6:00 PM",
      tuesday: "8:00 AM - 6:00 PM",
      wednesday: "8:00 AM - 6:00 PM",
      thursday: "8:00 AM - 6:00 PM",
      friday: "8:00 AM - 4:00 PM",
      saturday: "",
      sunday: ""
    },
    languages: ["English", "Hindi", "Urdu"],
    about: "Dr. Kumar is an experienced internist who provides comprehensive primary care for adults. He has expertise in managing chronic diseases like diabetes, hypertension, and heart disease.",
    profileImage: "https://images.unsplash.com/photo-1612349317150-e413f6a5b16d?w=300&h=300&fit=crop&crop=face"
  },
  {
    name: "Dr. Amanda Foster",
    specialization: "Psychiatry",
    qualifications: "MD, Board Certified Psychiatrist",
    experience: 14,
    hospital: "Mental Health Associates",
    location: "Denver, CO",
    phone: "(555) 789-0123",
    email: "amanda.foster@mentalhealthassoc.com",
    consultationFee: 280,
    rating: 4.9,
    totalReviews: 67,
    availability: {
      monday: "9:00 AM - 7:00 PM",
      tuesday: "9:00 AM - 7:00 PM",
      wednesday: "9:00 AM - 7:00 PM",
      thursday: "9:00 AM - 7:00 PM",
      friday: "9:00 AM - 5:00 PM",
      saturday: "10:00 AM - 3:00 PM",
      sunday: ""
    },
    languages: ["English", "German"],
    about: "Dr. Foster specializes in adult psychiatry with focus on anxiety, depression, and bipolar disorder. She uses evidence-based treatments including psychotherapy and medication management.",
    profileImage: "https://images.unsplash.com/photo-1594824475317-d8b5b0b0b8b8?w=300&h=300&fit=crop&crop=face"
  },
  {
    name: "Dr. David Park",
    specialization: "Ophthalmology",
    qualifications: "MD, Fellowship in Retinal Surgery",
    experience: 16,
    hospital: "Eye Care Specialists",
    location: "San Francisco, CA",
    phone: "(555) 890-1234",
    email: "david.park@eyecarespec.com",
    consultationFee: 260,
    rating: 4.7,
    totalReviews: 112,
    availability: {
      monday: "8:00 AM - 5:00 PM",
      tuesday: "8:00 AM - 5:00 PM",
      wednesday: "8:00 AM - 5:00 PM",
      thursday: "8:00 AM - 5:00 PM",
      friday: "8:00 AM - 3:00 PM",
      saturday: "",
      sunday: ""
    },
    languages: ["English", "Korean"],
    about: "Dr. Park is an ophthalmologist specializing in retinal diseases and surgery. He has performed thousands of eye surgeries and is known for his expertise in treating diabetic retinopathy and macular degeneration.",
    profileImage: "https://images.unsplash.com/photo-1582750433449-648ed127bb54?w=300&h=300&fit=crop&crop=face"
  }
];

async function populateDoctors() {
  try {
    // Connect to MongoDB
    await mongoose.connect(process.env.MONGODB_URI || 'mongodb://localhost:27017/healthcare_app');
    console.log('Connected to MongoDB');

    // Clear existing doctors
    await Doctor.deleteMany({});
    console.log('Cleared existing doctors');

    // Insert sample doctors
    const insertedDoctors = await Doctor.insertMany(sampleDoctors);
    console.log(`Inserted ${insertedDoctors.length} doctors`);

    console.log('Sample doctors populated successfully!');
    process.exit(0);
  } catch (error) {
    console.error('Error populating doctors:', error);
    process.exit(1);
  }
}

// Run the script
if (require.main === module) {
  populateDoctors();
}

module.exports = { populateDoctors, sampleDoctors };

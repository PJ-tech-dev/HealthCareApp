const express = require('express');
const Doctor = require('../models/doctor');
const authMiddleware = require('../middleware/auth');
const adminMiddleware = require('../middleware/admin');
const DoctorVisit = require('../models/doctorVisit');

const router = express.Router();

// Get all doctors with filtering and search
router.get('/', async (req, res) => {
  try {
    const {
      specialization,
      location,
      minRating,
      maxFee,
      search,
      sortBy = 'name',
      sortOrder = 'asc',
      page = 1,
      limit = 20
    } = req.query;

    // Build filter object
    let filter = { isActive: true };

    if (specialization) {
      filter.specialization = { $regex: specialization, $options: 'i' };
    }

    if (location) {
      filter.location = { $regex: location, $options: 'i' };
    }

    if (minRating) {
      filter.rating = { $gte: parseFloat(minRating) };
    }

    if (maxFee) {
      filter.consultationFee = { $lte: parseFloat(maxFee) };
    }

    if (search) {
      filter.$or = [
        { name: { $regex: search, $options: 'i' } },
        { specialization: { $regex: search, $options: 'i' } },
        { hospital: { $regex: search, $options: 'i' } },
        { location: { $regex: search, $options: 'i' } }
      ];
    }

    // Build sort object
    const sort = {};
    sort[sortBy] = sortOrder === 'desc' ? -1 : 1;

    // Execute query with pagination
    const skip = (parseInt(page) - 1) * parseInt(limit);
    const doctors = await Doctor.find(filter)
      .sort(sort)
      .skip(skip)
      .limit(parseInt(limit));

    const total = await Doctor.countDocuments(filter);

    res.json({
      doctors,
      pagination: {
        current: parseInt(page),
        pages: Math.ceil(total / parseInt(limit)),
        total,
        hasNext: skip + doctors.length < total,
        hasPrev: parseInt(page) > 1
      }
    });
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch doctors', error: error.message });
  }
});

// Get doctor by ID
router.get('/:id', async (req, res) => {
  try {
    const doctor = await Doctor.findById(req.params.id);
    if (!doctor) return res.status(404).json({ message: 'Doctor not found' });
    res.json(doctor);
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch doctor', error: error.message });
  }
});

// Get doctors by specialization
router.get('/specialization/:spec', async (req, res) => {
  try {
    const doctors = await Doctor.find({
      specialization: { $regex: req.params.spec, $options: 'i' },
      isActive: true
    }).sort({ rating: -1, name: 1 });
    res.json(doctors);
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch doctors', error: error.message });
  }
});

// Get all specializations
router.get('/meta/specializations', async (req, res) => {
  try {
    const specializations = await Doctor.distinct('specialization', { isActive: true });
    res.json(specializations.sort());
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch specializations', error: error.message });
  }
});

// Get all locations
router.get('/meta/locations', async (req, res) => {
  try {
    const locations = await Doctor.distinct('location', { isActive: true, location: { $ne: '' } });
    res.json(locations.sort());
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch locations', error: error.message });
  }
});

// Add doctor (admin only)
router.post('/', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const {
      name,
      specialization,
      qualifications,
      experience,
      hospital,
      location,
      phone,
      email,
      consultationFee,
      availability,
      languages,
      about,
      profileImage
    } = req.body;

    if (!name || !specialization) {
      return res.status(400).json({ message: 'Name and specialization are required' });
    }

    const doctor = new Doctor({
      name,
      specialization,
      qualifications: qualifications || '',
      experience: experience || 0,
      hospital: hospital || '',
      location: location || '',
      phone: phone || '',
      email: email || '',
      consultationFee: consultationFee || 0,
      availability: availability || {},
      languages: languages || [],
      about: about || '',
      profileImage: profileImage || ''
    });

    await doctor.save();
    res.status(201).json(doctor);
  } catch (error) {
    res.status(500).json({ message: 'Failed to create doctor', error: error.message });
  }
});

// Update doctor (admin only)
router.put('/:id', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const doctor = await Doctor.findByIdAndUpdate(
      req.params.id,
      { ...req.body, updatedAt: Date.now() },
      { new: true, runValidators: true }
    );

    if (!doctor) {
      return res.status(404).json({ message: 'Doctor not found' });
    }

    res.json(doctor);
  } catch (error) {
    res.status(500).json({ message: 'Failed to update doctor', error: error.message });
  }
});

// Delete doctor (admin only)
router.delete('/:id', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const doctor = await Doctor.findByIdAndUpdate(
      req.params.id,
      { isActive: false, updatedAt: Date.now() },
      { new: true }
    );

    if (!doctor) {
      return res.status(404).json({ message: 'Doctor not found' });
    }

    res.json({ message: 'Doctor deactivated successfully' });
  } catch (error) {
    res.status(500).json({ message: 'Failed to delete doctor', error: error.message });
  }
});

// Rate a doctor
router.post('/:id/rate', authMiddleware, async (req, res) => {
  try {
    const { rating, review } = req.body;
    const doctorId = req.params.id;

    if (!rating || rating < 1 || rating > 5) {
      return res.status(400).json({ message: 'Rating must be between 1 and 5' });
    }

    const doctor = await Doctor.findById(doctorId);
    if (!doctor) {
      return res.status(404).json({ message: 'Doctor not found' });
    }

    // Calculate new rating (simple average for now)
    const newTotalReviews = doctor.totalReviews + 1;
    const newRating = ((doctor.rating * doctor.totalReviews) + rating) / newTotalReviews;

    doctor.rating = Math.round(newRating * 10) / 10; // Round to 1 decimal place
    doctor.totalReviews = newTotalReviews;

    await doctor.save();

    res.json({
      message: 'Rating submitted successfully',
      doctor: {
        id: doctor._id,
        name: doctor.name,
        rating: doctor.rating,
        totalReviews: doctor.totalReviews
      }
    });
  } catch (error) {
    res.status(500).json({ message: 'Failed to submit rating', error: error.message });
  }
});

// Record a doctor visit
router.post('/visits', authMiddleware, async (req, res) => {
  try {
    const { username, doctorId, date, notes, rating, visitType } = req.body;
    if (!username || !doctorId) {
      return res.status(400).json({ message: 'Username and doctorId required' });
    }

    const visit = new DoctorVisit({
      username,
      doctorId,
      date: date || new Date(),
      notes: notes || '',
      rating: rating || null,
      visitType: visitType || 'consultation'
    });

    await visit.save();

    // Populate doctor information
    const populatedVisit = await DoctorVisit.findById(visit._id).populate('doctorId');

    res.status(201).json(populatedVisit);
  } catch (error) {
    res.status(500).json({ message: 'Failed to record visit', error: error.message });
  }
});

// Get doctor visits for a user
router.get('/visits/:username', authMiddleware, async (req, res) => {
  try {
    const visits = await DoctorVisit.find({ username: req.params.username }).populate('doctorId');
    res.json(visits);
  } catch (err) {
    res.status(500).json({ message: 'Failed to fetch visits', error: err.message });
  }
});

// Bulk operations for admin
router.post('/bulk/activate', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const { doctorIds } = req.body;
    if (!doctorIds || !Array.isArray(doctorIds)) {
      return res.status(400).json({ message: 'Doctor IDs array required' });
    }

    const result = await Doctor.updateMany(
      { _id: { $in: doctorIds } },
      { isActive: true, updatedAt: Date.now() }
    );

    res.json({
      message: `${result.modifiedCount} doctors activated`,
      modifiedCount: result.modifiedCount
    });
  } catch (error) {
    res.status(500).json({ message: 'Failed to activate doctors', error: error.message });
  }
});

router.post('/bulk/deactivate', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const { doctorIds } = req.body;
    if (!doctorIds || !Array.isArray(doctorIds)) {
      return res.status(400).json({ message: 'Doctor IDs array required' });
    }

    const result = await Doctor.updateMany(
      { _id: { $in: doctorIds } },
      { isActive: false, updatedAt: Date.now() }
    );

    res.json({
      message: `${result.modifiedCount} doctors deactivated`,
      modifiedCount: result.modifiedCount
    });
  } catch (error) {
    res.status(500).json({ message: 'Failed to deactivate doctors', error: error.message });
  }
});

// Get doctor statistics (admin only)
router.get('/admin/stats', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const totalDoctors = await Doctor.countDocuments();
    const activeDoctors = await Doctor.countDocuments({ isActive: true });
    const inactiveDoctors = await Doctor.countDocuments({ isActive: false });

    const specializations = await Doctor.aggregate([
      { $match: { isActive: true } },
      { $group: { _id: '$specialization', count: { $sum: 1 } } },
      { $sort: { count: -1 } }
    ]);

    const topRatedDoctors = await Doctor.find({ isActive: true })
      .sort({ rating: -1, totalReviews: -1 })
      .limit(5)
      .select('name specialization rating totalReviews');

    const recentlyAdded = await Doctor.find({ isActive: true })
      .sort({ createdAt: -1 })
      .limit(5)
      .select('name specialization createdAt');

    res.json({
      overview: {
        total: totalDoctors,
        active: activeDoctors,
        inactive: inactiveDoctors
      },
      specializations,
      topRated: topRatedDoctors,
      recentlyAdded
    });
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch statistics', error: error.message });
  }
});

module.exports = router;
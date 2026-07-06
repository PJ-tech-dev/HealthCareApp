const express = require('express');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const User = require('../models/user');
const authMiddleware = require('../middleware/auth');
const adminMiddleware = require('../middleware/admin');

const router = express.Router();
const SECRET = process.env.JWT_SECRET || 'fallback-secret-key';

// Register
router.post('/register', async (req, res) => {
  try {
    console.log('Registration request received:', req.body);
    const { username, password, email } = req.body;
    
    if (!username || !password) {
      console.log('Missing username or password');
      return res.status(400).json({ message: 'Username and password required' });
    }
    
    if (username.length < 3) {
      console.log('Username too short');
      return res.status(400).json({ message: 'Username must be at least 3 characters long' });
    }
    
    if (password.length < 6) {
      console.log('Password too short');
      return res.status(400).json({ message: 'Password must be at least 6 characters long' });
    }
    
    // Check for existing username
    const existingUser = await User.findOne({ username });
    if (existingUser) {
      console.log('User already exists:', username);
      return res.status(400).json({ message: 'Username already exists' });
    }
    
    // Check for existing email if provided
    if (email && email.trim()) {
      const existingEmail = await User.findOne({ email: email.trim().toLowerCase() });
      if (existingEmail) {
        console.log('Email already exists:', email);
        return res.status(400).json({ message: 'Email already exists' });
      }
    }
    
    const hashed = await bcrypt.hash(password, 10);
    const userData = {
      username: username.trim(),
      password: hashed
    };
    
    // Only add email if it's provided and not empty
    if (email && email.trim()) {
      userData.email = email.trim().toLowerCase();
    }
    
    const user = new User(userData);
    
    await user.save();
    
    console.log('User registered successfully:', username);
    res.status(201).json({ message: 'User registered successfully' });
  } catch (error) {
    console.error('Registration error:', error);
    
    // Handle MongoDB validation errors
    if (error.name === 'ValidationError') {
      const messages = Object.values(error.errors).map(err => err.message);
      return res.status(400).json({ message: messages.join(', ') });
    }
    
    // Handle MongoDB duplicate key errors
    if (error.code === 11000) {
      const field = Object.keys(error.keyPattern)[0];
      return res.status(400).json({ message: `${field} already exists` });
    }
    
    res.status(500).json({ message: 'Registration failed', error: error.message });
  }
});

// Login
router.post('/login', async (req, res) => {
  try {
    console.log('Login request received:', req.body);
    const { username, password } = req.body;
    
    if (!username || !password) {
      console.log('Missing username or password');
      return res.status(400).json({ message: 'Username and password required' });
    }
    
    const user = await User.findOne({ username });
    if (!user) {
      console.log('User not found:', username);
      return res.status(400).json({ message: 'Invalid credentials' });
    }
    
    const valid = await bcrypt.compare(password, user.password);
    if (!valid) {
      console.log('Invalid password for user:', username);
      return res.status(400).json({ message: 'Invalid credentials' });
    }
    
    const token = jwt.sign({
      id: user._id,
      username,
      role: user.role
    }, SECRET, { expiresIn: '7d' });
    console.log('Login successful for user:', username);

    // Update last login and reset login attempts
    await user.resetLoginAttempts();

    res.json({
      token,
      user: {
        username: user.username,
        email: user.email,
        role: user.role,
        profile: user.profile
      }
    });
  } catch (error) {
    console.error('Login error:', error);
    res.status(500).json({ message: 'Login failed', error: error.message });
  }
});

// Get current user profile (legacy - deprecated)
router.get('/profile', authMiddleware, async (req, res) => {
  try {
    const user = await User.findOne({ username: req.user.username })
      .select('-password -passwordResetToken -emailVerificationToken');

    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    res.json(user);
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch profile', error: error.message });
  }
});

// Get secure user profile (minimal data exposure)
router.get('/secure-profile', authMiddleware, async (req, res) => {
  try {
    const user = await User.findOne({ username: req.user.username })
      .select('username email displayName initials preferredName securitySettings privacySettings createdAt lastLogin');

    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    // Return only essential, non-sensitive data
    const secureProfile = {
      username: user.username,
      email: user.email,
      displayName: user.displayName || '',
      initials: user.initials || '',
      preferredName: user.preferredName || '',
      securitySettings: {
        twoFactorEnabled: user.securitySettings?.twoFactorEnabled || false,
        loginNotifications: user.securitySettings?.loginNotifications !== false,
        dataEncryption: user.securitySettings?.dataEncryption !== false,
        sessionTimeout: user.securitySettings?.sessionTimeout || 30
      },
      privacySettings: {
        profileVisibility: user.privacySettings?.profileVisibility || 'private',
        dataSharing: user.privacySettings?.dataSharing || false,
        analyticsOptOut: user.privacySettings?.analyticsOptOut !== false,
        marketingOptOut: user.privacySettings?.marketingOptOut !== false
      },
      accountInfo: {
        createdAt: user.createdAt,
        lastLogin: user.lastLogin
      }
    };

    res.json(secureProfile);
  } catch (error) {
    console.error('Secure profile fetch error:', error);
    res.status(500).json({ message: 'Failed to fetch secure profile', error: error.message });
  }
});

// Update user profile (legacy - deprecated)
router.put('/profile', authMiddleware, async (req, res) => {
  try {
    const { profile, medicalInfo, settings } = req.body;
    const updateData = {};

    if (profile) updateData.profile = { ...profile };
    if (medicalInfo) updateData.medicalInfo = { ...medicalInfo };
    if (settings) updateData.settings = { ...settings };

    const user = await User.findOneAndUpdate(
      { username: req.user.username },
      { $set: updateData },
      { new: true, runValidators: true }
    ).select('-password -passwordResetToken -emailVerificationToken');

    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    res.json(user);
  } catch (error) {
    res.status(500).json({ message: 'Failed to update profile', error: error.message });
  }
});

// Update secure user profile (minimal data exposure)
router.put('/secure-profile', authMiddleware, async (req, res) => {
  try {
    const { basicInfo, securitySettings, privacySettings } = req.body;
    const updateData = {};

    // Validate and sanitize basic info
    if (basicInfo) {
      if (basicInfo.displayName) {
        // Sanitize display name
        const sanitizedDisplayName = basicInfo.displayName.trim().substring(0, 50);
        if (sanitizedDisplayName.length < 1) {
          return res.status(400).json({ message: 'Display name is required' });
        }
        updateData.displayName = sanitizedDisplayName;
      }

      if (basicInfo.initials) {
        // Sanitize initials
        const sanitizedInitials = basicInfo.initials.trim().substring(0, 5);
        updateData.initials = sanitizedInitials;
      }

      if (basicInfo.preferredName) {
        // Sanitize preferred name
        const sanitizedPreferredName = basicInfo.preferredName.trim().substring(0, 30);
        updateData.preferredName = sanitizedPreferredName;
      }
    }

    // Validate and update security settings
    if (securitySettings) {
      updateData.securitySettings = {
        twoFactorEnabled: Boolean(securitySettings.twoFactorEnabled),
        loginNotifications: Boolean(securitySettings.loginNotifications),
        dataEncryption: Boolean(securitySettings.dataEncryption),
        sessionTimeout: Math.min(Math.max(parseInt(securitySettings.sessionTimeout) || 30, 5), 120)
      };
    }

    // Validate and update privacy settings
    if (privacySettings) {
      const validVisibilityOptions = ['private', 'limited', 'public'];
      updateData.privacySettings = {
        profileVisibility: validVisibilityOptions.includes(privacySettings.profileVisibility)
          ? privacySettings.profileVisibility : 'private',
        dataSharing: Boolean(privacySettings.dataSharing),
        analyticsOptOut: Boolean(privacySettings.analyticsOptOut),
        marketingOptOut: Boolean(privacySettings.marketingOptOut)
      };
    }

    const user = await User.findOneAndUpdate(
      { username: req.user.username },
      updateData,
      { new: true, runValidators: true }
    ).select('username email displayName initials preferredName securitySettings privacySettings');

    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    // Return secure profile data
    const secureProfile = {
      username: user.username,
      email: user.email,
      displayName: user.displayName || '',
      initials: user.initials || '',
      preferredName: user.preferredName || '',
      securitySettings: user.securitySettings || {},
      privacySettings: user.privacySettings || {}
    };

    res.json(secureProfile);
  } catch (error) {
    console.error('Secure profile update error:', error);
    res.status(500).json({ message: 'Failed to update secure profile', error: error.message });
  }
});

// Change password
router.put('/change-password', authMiddleware, async (req, res) => {
  try {
    const { currentPassword, newPassword } = req.body;

    if (!currentPassword || !newPassword) {
      return res.status(400).json({ message: 'Current password and new password required' });
    }

    if (newPassword.length < 6) {
      return res.status(400).json({ message: 'New password must be at least 6 characters long' });
    }

    const user = await User.findOne({ username: req.user.username });
    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    const isValidPassword = await bcrypt.compare(currentPassword, user.password);
    if (!isValidPassword) {
      return res.status(400).json({ message: 'Current password is incorrect' });
    }

    const hashedNewPassword = await bcrypt.hash(newPassword, 10);
    user.password = hashedNewPassword;
    await user.save();

    res.json({ message: 'Password changed successfully' });
  } catch (error) {
    res.status(500).json({ message: 'Failed to change password', error: error.message });
  }
});

// Delete account
router.delete('/account', authMiddleware, async (req, res) => {
  try {
    const { password } = req.body;

    if (!password) {
      return res.status(400).json({ message: 'Password required to delete account' });
    }

    const user = await User.findOne({ username: req.user.username });
    if (!user) {
      return res.status(404).json({ message: 'User not found' });
    }

    const isValidPassword = await bcrypt.compare(password, user.password);
    if (!isValidPassword) {
      return res.status(400).json({ message: 'Incorrect password' });
    }

    // Soft delete by deactivating account
    user.isActive = false;
    await user.save();

    res.json({ message: 'Account deactivated successfully' });
  } catch (error) {
    res.status(500).json({ message: 'Failed to delete account', error: error.message });
  }
});

// Admin routes
// Get all users (admin only)
router.get('/admin/users', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const {
      page = 1,
      limit = 20,
      search,
      role,
      isActive,
      sortBy = 'createdAt',
      sortOrder = 'desc'
    } = req.query;

    const filter = {};

    if (search) {
      filter.$or = [
        { username: { $regex: search, $options: 'i' } },
        { email: { $regex: search, $options: 'i' } },
        { 'profile.firstName': { $regex: search, $options: 'i' } },
        { 'profile.lastName': { $regex: search, $options: 'i' } }
      ];
    }

    if (role) filter.role = role;
    if (isActive !== undefined) filter.isActive = isActive === 'true';

    const sort = {};
    sort[sortBy] = sortOrder === 'desc' ? -1 : 1;

    const skip = (parseInt(page) - 1) * parseInt(limit);

    const users = await User.find(filter)
      .select('-password -passwordResetToken -emailVerificationToken')
      .sort(sort)
      .skip(skip)
      .limit(parseInt(limit));

    const total = await User.countDocuments(filter);

    res.json({
      users,
      pagination: {
        current: parseInt(page),
        pages: Math.ceil(total / parseInt(limit)),
        total,
        hasNext: skip + users.length < total,
        hasPrev: parseInt(page) > 1
      }
    });
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch users', error: error.message });
  }
});

// Get user statistics (admin only)
router.get('/admin/stats', authMiddleware, adminMiddleware, async (req, res) => {
  try {
    const totalUsers = await User.countDocuments();
    const activeUsers = await User.countDocuments({ isActive: true });
    const inactiveUsers = await User.countDocuments({ isActive: false });
    const adminUsers = await User.countDocuments({ role: 'admin' });
    const doctorUsers = await User.countDocuments({ role: 'doctor' });
    const regularUsers = await User.countDocuments({ role: 'user' });

    const recentUsers = await User.find({ isActive: true })
      .select('username email role createdAt profile.firstName profile.lastName')
      .sort({ createdAt: -1 })
      .limit(10);

    const usersByMonth = await User.aggregate([
      {
        $group: {
          _id: {
            year: { $year: '$createdAt' },
            month: { $month: '$createdAt' }
          },
          count: { $sum: 1 }
        }
      },
      { $sort: { '_id.year': -1, '_id.month': -1 } },
      { $limit: 12 }
    ]);

    res.json({
      overview: {
        total: totalUsers,
        active: activeUsers,
        inactive: inactiveUsers,
        admins: adminUsers,
        doctors: doctorUsers,
        regular: regularUsers
      },
      recentUsers,
      usersByMonth
    });
  } catch (error) {
    res.status(500).json({ message: 'Failed to fetch statistics', error: error.message });
  }
});

module.exports = router;
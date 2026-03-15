# 📚 Study Tracker - Advanced Learning Management System

A modern, feature-rich Study Tracker application built with Flask. Track your study sessions, set goals, monitor progress, and maintain learning streaks.

## ✨ Features

### Core Features
- **User Authentication**: Secure login/signup with password hashing
- **Study Sessions**: Track study topics and hours with timestamps
- **Dashboard**: View all study records with pagination
- **Statistics**: Total hours, days studied, topics covered, average hours/day
- **Study Streak**: Track your consecutive study days
- **User Profile**: View account information and study statistics

### Analytics & Visualization
- **Multiple Charts**:
  - Daily study hours chart
  - Weekly study hours chart
  - Monthly study hours chart
  - Study hours by topic chart
- **Data Export**: Export all study data to CSV format
- **API Statistics**: JSON statistics endpoint

### Goal Management
- **Create Goals**: Set study targets with deadlines
- **Track Progress**: Monitor goal completion
- **Goal Organization**: Manage multiple concurrent goals

### User Settings
- **Daily Goal Configuration**: Set personal daily study targets
- **Dark Mode**: Toggle between light and dark themes
- **Password Management**: Change password securely
- **Theme Persistence**: Settings saved in database

### Security Features
- **Password Hashing**: Uses pbkdf2:sha256 encryption
- **CSRF Protection**: Flask-WTF CSRF protection implemented
- **Input Validation**: Comprehensive validation for all inputs
- **Session Management**: Secure session handling
- **Logging**: All important actions logged

## 🚀 Installation & Setup

### Prerequisites
- Python 3.8+
- pip (Python package manager)

### Step 1: Clone/Download the Repository
```bash
cd "d:\daily study websit"
```

### Step 2: Create Virtual Environment (Recommended)
```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Run the Application
```bash
python app.py
```

The application will start at `http://localhost:5000`

## 📖 Usage Guide

### 1. **Sign Up**
- Navigate to `/signup`
- Fill in username and password (password must contain uppercase, lowercase, and numbers)
- Create account successfully

### 2. **Login**
- Navigate to `/` (root)
- Enter your credentials
- Optional: Check "Remember me" (future feature)

### 3. **Dashboard**
- Add study sessions with topic and hours
- View all study records with pagination
- Delete records as needed
- Monitor statistics in real-time

### 4. **Charts & Analytics**
- View different chart types:
  - Daily: Bar chart of study hours each day
  - Weekly: Aggregated weekly hours
  - Monthly: Month-by-month progress
  - Topic: Hours split by study topic
- Charts are automatically generated from your data

### 5. **Goals Management**
- Create study goals with name and target hours
- Add optional deadline for each goal
- Track multiple goals simultaneously
- Delete completed goals

### 6. **Profile**
- View account information
- See total hours studied
- Check account creation date and last login
- Access all quick links

### 7. **Settings**
- **Daily Goal**: Set your target hours per day
- **Dark Mode**: Toggle theme preference
- **Change Password**: Update your password securely

### 8. **Export Data**
- Download all study records as CSV
- Import into spreadsheets or other tools

## 📁 Project Structure

```
daily study websit/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── study.db               # SQLite database (auto-created)
├── app.log                # Application logs
├── static/
│   └── chart.png          # Generated charts
└── templates/
    ├── index.html         # Dashboard view
    ├── login.html         # Login page
    ├── signup.html        # Sign-up page
    ├── dashboard.html     # Main dashboard
    ├── profile.html       # User profile page
    ├── settings.html      # Settings page
    ├── goals.html         # Goals management page
    ├── 404.html           # 404 error page
    └── 500.html           # 500 error page
```

## 🗄️ Database Schema

### users table
- id: Primary Key
- username: Unique username
- password: Hashed password
- email: Email address (optional)
- created_at: Account creation timestamp
- daily_goal: Daily study target (hours)
- last_login: Last login timestamp
- verified: Email verification status

### study table
- id: Primary Key
- username: Foreign key to users
- date: Study date (YYYY-MM-DD)
- topic: Study topic
- hours: Hours studied (decimal)
- created_at: Record creation timestamp

### goals table
- id: Primary Key
- username: Foreign key to users
- goal_name: Goal description
- target_hours: Target hours to achieve
- deadline: Goal deadline (optional)
- completed: Completion status
- created_at: Goal creation timestamp

### user_settings table
- id: Primary Key
- username: Foreign key to users
- dark_mode: Theme preference (boolean)
- email_notifications: Email notification preference
- theme: Theme selection

## 🔐 Security Best Practices

1. **Password Security**
   - Passwords must be 6-50 characters
   - Must include uppercase, lowercase, and numbers
   - Stored as hashed values using pbkdf2:sha256

2. **Input Validation**
   - All user inputs validated server-side
   - Field length restrictions enforced
   - SQL injection prevention with parameterized queries

3. **Session Management**
   - Secure session tokens
   - Login required for protected routes
   - Automatic logout functionality

4. **Error Handling**
   - Comprehensive error logging
   - User-friendly error messages
   - No sensitive info in error messages

## 📊 Analytics Features

### Statistics Available
- Total hours studied
- Number of study sessions
- Number of days studied
- Number of unique topics
- Average hours per study day
- Current study streak

### Charts Generated
- Bar charts for daily/weekly/monthly analysis
- Topic-wise distribution
- Automatic chart generation and caching

## 🎨 UI/UX Features

- **Responsive Design**: Works on desktop, tablet, mobile
- **Dark Mode**: Easy on eyes for night studying
- **Bootstrap 5**: Modern UI framework
- **Smooth Animations**: Hover effects and transitions
- **Flash Messages**: Real-time feedback for actions
- **Pagination**: Efficient data display in dashboard

## 🔧 Advanced Usage

### Access Logs
Application logs are saved in `app.log`:
```bash
tail -f app.log  # View live logs
```

### Database Management
The SQLite database is stored as `study.db`:
```bash
# View database with command-line client
sqlite3 study.db

# Query examples
SELECT * FROM users;
SELECT * FROM study WHERE username='your_username';
```

### API Endpoints
- `GET /api/statistics` - Get JSON statistics for current user
- Authentication required for all endpoints

## 📦 Dependencies

- **Flask**: Web framework
- **Flask-WTF**: CSRF protection
- **Werkzeug**: Password hashing utilities
- **matplotlib**: Chart generation
- **python-dateutil**: Date utilities

## 🐛 Troubleshooting

### Port Already in Use
```bash
# Change port in app.py
app.run(debug=True, port=5001)
```

### Database Errors
```bash
# Reset database (WARNING: deletes all data)
rm study.db
python app.py
```

### Import Errors
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

## 📝 Future Enhancements

- [ ] Email verification for sign-up
- [ ] Password reset via email
- [ ] Social sharing of achievements
- [ ] Study groups and collaboration
- [ ] Mobile app (React Native)
- [ ] AI-powered study recommendations
- [ ] Advanced analytics and insights
- [ ] Integration with calendar apps
- [ ] Habits tracking
- [ ] Achievement badges

## 📄 License

This project is open source and available for educational purposes.

## 🤝 Support

For issues or questions, please check:
1. Logs in `app.log` file
2. Browser console for JavaScript errors
3. Database integrity with sqlite3 cli

## 💡 Tips for Success

1. **Set Realistic Goals**: Start with achievable daily targets
2. **Be Consistent**: Study regularly to maintain your streak
3. **Track Everything**: Log all study sessions, even short ones
4. **Review Progress**: Check charts weekly to see your growth
5. **Update Goals**: Adjust goals as you progress
6. **Use Dark Mode**: Study comfortably for longer sessions

---

**Happy Learning! 📚**

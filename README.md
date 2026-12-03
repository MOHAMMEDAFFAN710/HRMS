# HRMS — Healthcare Management Platform

HRMS is a full-stack healthcare management and teleconsultation platform with a React frontend and Django backend. It provides patient-facing health resources, appointment workflows, a doctor workspace, and an AI-assisted healthcare experience.

## Features

- Patient and doctor healthcare interfaces
- Appointment details and consultation workflow
- In-progress appointment status and video consultation actions
- Multilingual health awareness content
- Searchable health topics and categories
- Personalized healthcare dashboard experience
- Django REST backend with React client integration
- AI, ML, WebSocket, and real-time communication support

## Technology Stack

### Frontend

- React 19
- React Router DOM
- Axios
- Socket.IO Client
- GSAP and Three.js
- Create React App

### Backend

- Python
- Django 5
- Django REST Framework
- Django CORS Headers
- Django Channels and Redis support
- TensorFlow and related machine-learning libraries
- Google Generative AI integration
- WebSockets and real-time communication support

## Repository Structure

```text
HRMS/
├── healthcare_backend/
│   ├── api/                  # API application modules
│   ├── data/                 # Data resources
│   ├── healthcare_backend/   # Django project settings
│   ├── ml/                   # Machine learning modules
│   ├── manage.py             # Django command-line entry point
│   ├── requirements.txt      # Python dependencies
│   └── Procfile.txt          # Process configuration
├── healthcare_frontend/
│   ├── public/               # Public and static assets
│   ├── src/                  # React source code
│   ├── build/                # Production build output
│   └── package.json          # Frontend scripts and dependencies
├── ChatConsult1.js           # Consultation-related script
└── .gitignore
```

## Language Composition

| Language | Share |
|---|---:|
| Python | 47.1% |
| JavaScript | 41.3% |
| CSS | 11.3% |
| HTML | 0.3% |

## Getting Started

### Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer
- npm
- A Django-supported database
- Redis if using Channels or real-time features

## Backend Setup

```bash
cd healthcare_backend
python -m venv venv
```

Activate the virtual environment:

**Windows**

```bash
venv\Scripts\activate
```

**macOS / Linux**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run migrations and start Django:

```bash
python manage.py migrate
python manage.py runserver
```

The backend normally runs at:

```text
http://localhost:8000
```

Review `healthcare_backend/healthcare_backend/settings.py` for database, CORS, API, and environment configuration.

## Frontend Setup

Open a second terminal:

```bash
cd healthcare_frontend
npm install
npm start
```

The React application normally runs at:

```text
http://localhost:3000
```

The frontend package is configured with a proxy to:

```text
http://localhost:8000
```

## Available Frontend Scripts

```bash
npm start      # Start the development server
npm run build  # Create a production build
npm test       # Run frontend tests
npm run eject  # Eject Create React App configuration
```

## Environment Variables

Create appropriate environment files or export variables before starting the application. Keep API keys and credentials private.

Common configuration may include:

- Django `SECRET_KEY`
- Database connection settings
- Django `DEBUG` setting
- Google AI API credentials
- CORS and frontend URLs
- Redis connection details
- Third-party service keys

Never commit credentials, secrets, database passwords, or private API keys to GitHub.

## Production Build

```bash
cd healthcare_frontend
npm run build
```

The production assets are generated in:

```text
healthcare_frontend/build/
```

Deploy the Django backend and React build using your preferred hosting platform. Configure the frontend API URL and Django CORS/settings for the deployment domain.

## Contributing

1. Fork the repository
2. Create a feature branch:

```bash
git checkout -b feature/your-feature
```

3. Make and test your changes
4. Commit with a clear message
5. Push the branch and open a pull request
##Results
<img width="1920" height="1080" alt="Screenshot_20261203_110529" src="https://github.com/user-attachments/assets/99088385-74ef-42b8-8ff4-7a4ada7e5517" />
<img width="1920" height="1080" alt="Screenshot_20261203_110513" src="https://github.com/user-attachments/assets/868aa77a-2053-4e7a-8b7f-1012f7a159af" />
<img width="1920" height="1080" alt="Screenshot_20261202_183339" src="https://github.com/user-attachments/assets/c49e6d63-7bef-4e90-b630-5fd8106963e9" />


<img width="1920" height="1080" alt="Screenshot_20261203_110549" src="https://github.com/user-attachments/assets/4a3ce898-bee8-432d-b66b-780ea668fdeb" />
<img width="1920" height="1080" alt="Screenshot_20261203_110401" src="https://github.com/user-attachments/assets/1ab0938a-1457-4243-8a7f-a7644b3c512e" />
<img width="1920" height="1080" alt="Screenshot_20261203_110438" src="https://github.com/user-attachments/assets/e9962424-28a5-417b-aa29-a429c854ec6f" />


<img width="1920" height="1080" alt="Screenshot_20261203_110450" src="https://github.com/user-attachments/assets/136779d6-56cb-405e-89b1-46025c146ac3" />






## License

No license has been added to this repository. Add a `LICENSE` file if you intend to define usage and distribution permissions.

## Repository

- **GitHub:** https://github.com/MOHAMMEDAFFAN710/HRMS
- **Owner:** [MOHAMMEDAFFAN710](https://github.com/MOHAMMEDAFFAN710)

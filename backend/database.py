"""
database.py — SQLite schema creation and massive realistic data seeding
"""
import sqlite3
import hashlib
import os
import random
import json
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database', 'recommendation.db')

def get_db_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    # If the DB exists, we want to drop and recreate for the V2 upgrade to apply schema changes
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except:
            pass

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.executescript('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT,
            full_name TEXT,
            avatar_color TEXT,
            skills TEXT DEFAULT '[]',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            difficulty TEXT,
            duration_hours INTEGER,
            instructor TEXT,
            emoji TEXT,
            tags TEXT DEFAULT '[]',
            youtube_link TEXT,
            docs_link TEXT,
            rating_count INTEGER DEFAULT 0,
            avg_rating REAL DEFAULT 0.0
        );

        CREATE TABLE interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course_id INTEGER NOT NULL,
            rating REAL NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (course_id) REFERENCES courses(id),
            UNIQUE(user_id, course_id)
        );
    ''')

    # ─── 1. Seed Realistic Courses ────────────────────────────────────────────────
    course_data = [
        # Frontend
        ("React - The Complete Guide (incl Hooks, React Router, Redux)", "Frontend", "Dive in and learn React.js from scratch! Learn Reactjs, Hooks, Redux, React Routing, Next.js, Best Practices and way more!", "Beginner", 48, "Maximilian Schwarzmüller", "⚛️", ["React", "JavaScript", "Frontend", "Redux", "Hooks"], "https://youtube.com/results?search_query=react+tutorial", "https://react.dev"),
        ("The Web Developer Bootcamp 2024", "Frontend", "10 Hours of React just added. Become a Developer With ONE course - HTML, CSS, JavaScript, React, Node, MongoDB and More!", "Beginner", 74, "Colt Steele", "🌐", ["HTML", "CSS", "JavaScript", "React", "Node.js"], "https://youtube.com/results?search_query=web+development+bootcamp", "https://developer.mozilla.org"),
        ("Advanced CSS and Sass: Flexbox, Grid, Animations", "Frontend", "The most advanced and modern CSS course on the internet: master flexbox, CSS Grid, responsive design, and so much more.", "Intermediate", 28, "Jonas Schmedtmann", "🎨", ["CSS", "Sass", "Flexbox", "Grid", "Frontend"], "https://youtube.com/results?search_query=advanced+css+tutorial", "https://css-tricks.com"),
        ("Vue - The Complete Guide (w/ Router, Vuex, Composition API)", "Frontend", "Vue.js is an awesome JavaScript Framework for building Frontend Applications! Vuejs mixes the Best of Angular + React!", "Intermediate", 32, "Maximilian Schwarzmüller", "💚", ["Vue.js", "JavaScript", "Frontend", "Composition API"], "https://youtube.com/results?search_query=vuejs+tutorial", "https://vuejs.org"),
        ("Angular - The Complete Guide (2024 Edition)", "Frontend", "Master Angular 17 (formerly 'Angular 2') and build awesome, reactive web apps with the successor of Angular.js", "Intermediate", 35, "Maximilian Schwarzmüller", "🅰️", ["Angular", "TypeScript", "Frontend"], "https://youtube.com/results?search_query=angular+tutorial", "https://angular.io"),
        ("Next.js 14 & React - The Complete Guide", "Frontend", "Learn NextJS 14 from the ground up and build fullstack ReactJS + NextJS apps with the App Router or Pages Router!", "Advanced", 31, "Academind", "▲", ["Next.js", "React", "Frontend", "Fullstack"], "https://youtube.com/results?search_query=nextjs+14+tutorial", "https://nextjs.org/docs"),
        ("TypeScript: The Complete Developer's Guide", "Frontend", "Master Typescript by learning popular design patterns and building complex projects. Includes React and Express!", "Intermediate", 24, "Stephen Grider", "🔷", ["TypeScript", "JavaScript", "Frontend", "Backend"], "https://youtube.com/results?search_query=typescript+tutorial", "https://www.typescriptlang.org/docs/"),
        ("Modern HTML & CSS From The Beginning (Including Sass)", "Frontend", "Build modern responsive websites & UIs with HTML5, CSS3 & Sass! Learn Flex & CSS Grid", "Beginner", 21, "Brad Traversy", "🏗️", ["HTML", "CSS", "Sass", "Frontend"], "https://youtube.com/results?search_query=html+css+crash+course", "https://developer.mozilla.org"),

        # Backend
        ("Node.js, Express, MongoDB & More: The Complete Bootcamp", "Backend", "Master Node by building a real-world RESTful API and web app (with authentication, Node.js security, payments & more)", "Intermediate", 42, "Jonas Schmedtmann", "🟩", ["Node.js", "Express", "MongoDB", "Backend", "API"], "https://youtube.com/results?search_query=nodejs+express+tutorial", "https://nodejs.org/en/docs/"),
        ("Python and Django Full Stack Web Developer Bootcamp", "Backend", "Learn to build websites with HTML , CSS , Bootstrap , Javascript , jQuery , Python 3 , and Django!", "Beginner", 32, "Jose Portilla", "🐍", ["Python", "Django", "Backend", "Fullstack"], "https://youtube.com/results?search_query=django+tutorial", "https://docs.djangoproject.com"),
        ("Spring Boot 3, Spring 6 & Hibernate for Beginners", "Backend", "Includes Spring Boot 3, Spring 6, Hibernate, REST API, Spring MVC, Spring Security, Thymeleaf, JPA, Maven", "Beginner", 40, "Chad Darby", "🍃", ["Java", "Spring Boot", "Hibernate", "Backend"], "https://youtube.com/results?search_query=spring+boot+3+tutorial", "https://spring.io/projects/spring-boot"),
        ("Go: The Complete Developer's Guide (Golang)", "Backend", "Master Golang fundamentals, learn concurrency, and build scalable backends.", "Intermediate", 22, "Stephen Grider", "🐹", ["Go", "Golang", "Backend", "Concurrency"], "https://youtube.com/results?search_query=golang+tutorial", "https://go.dev/doc/"),
        ("Building Microservices with Node.js and React", "Backend", "Build, deploy, and scale an E-Commerce app using Microservices built with Node, React, Docker and Kubernetes", "Advanced", 54, "Stephen Grider", "🧱", ["Microservices", "Node.js", "Docker", "Kubernetes", "Backend"], "https://youtube.com/results?search_query=microservices+tutorial", "https://microservices.io/"),
        ("Mastering Backend Development with C# and .NET 8", "Backend", "Comprehensive guide to building enterprise-grade APIs and microservices with .NET 8, C#, and Entity Framework Core.", "Intermediate", 45, "Mosh Hamedani", "🟣", ["C#", ".NET", "Backend", "API"], "https://youtube.com/results?search_query=dotnet+8+api+tutorial", "https://learn.microsoft.com/en-us/dotnet/"),
        ("GraphQL with React: The Complete Developers Guide", "Backend", "Learn and master GraphQL by building real web apps with React and Node", "Intermediate", 13, "Stephen Grider", "🕸️", ["GraphQL", "React", "Node.js", "API"], "https://youtube.com/results?search_query=graphql+tutorial", "https://graphql.org/learn/"),

        # Data Science & ML
        ("Machine Learning A-Z: AI, Python & R", "Data Science", "Learn to create Machine Learning Algorithms in Python and R from two Data Science experts.", "Intermediate", 44, "Kirill Eremenko", "🤖", ["Machine Learning", "Python", "R", "AI", "Data Science"], "https://youtube.com/results?search_query=machine+learning+tutorial", "https://scikit-learn.org"),
        ("Python for Data Science and Machine Learning Bootcamp", "Data Science", "Learn how to use NumPy, Pandas, Seaborn , Matplotlib , Plotly , Scikit-Learn , Machine Learning, Tensorflow , and more!", "Beginner", 25, "Jose Portilla", "📊", ["Python", "Data Science", "Pandas", "Machine Learning"], "https://youtube.com/results?search_query=python+data+science+tutorial", "https://pandas.pydata.org/docs/"),
        ("Deep Learning A-Z: Artificial Neural Networks", "Data Science", "Learn to create Deep Learning Algorithms in Python from two Machine Learning & Data Science experts.", "Advanced", 22, "Kirill Eremenko", "🧠", ["Deep Learning", "Neural Networks", "Python", "AI"], "https://youtube.com/results?search_query=deep+learning+tutorial", "https://www.tensorflow.org/tutorials"),
        ("Data Engineering Basics for Beginners", "Data Science", "Learn the fundamentals of data engineering, ETL pipelines, data warehouses, and data lakes.", "Beginner", 15, "Andreas Kretz", "🗄️", ["Data Engineering", "ETL", "Databases"], "https://youtube.com/results?search_query=data+engineering+for+beginners", "https://aws.amazon.com/big-data/datalakes-and-analytics/"),
        ("Apache Spark 3 - Databricks Certified Associate Developer", "Data Science", "Pass the Databricks Certified Associate Developer for Apache Spark 3.0 Exam with confidence!", "Intermediate", 12, "Frank Kane", "⚡", ["Apache Spark", "Databricks", "Data Engineering", "Python"], "https://youtube.com/results?search_query=apache+spark+tutorial", "https://spark.apache.org/docs/latest/"),
        ("SQL for Data Science", "Data Science", "Master SQL for Data Analysis, Data Science, and Data Engineering. Write complex queries and optimize them.", "Beginner", 18, "Jose Portilla", "🗃️", ["SQL", "Data Analysis", "Database"], "https://youtube.com/results?search_query=sql+for+data+science", "https://mode.com/sql-tutorial/"),

        # DevOps & Cloud
        ("Docker Mastery: with Kubernetes +Swarm from a Docker Captain", "DevOps", "Build, test, deploy containers with the best mega-course on Docker, Kubernetes, Compose, Swarm and Registry using DevOps", "Intermediate", 21, "Bret Fisher", "🐳", ["Docker", "Kubernetes", "DevOps", "Containers"], "https://youtube.com/results?search_query=docker+tutorial", "https://docs.docker.com/"),
        ("Ultimate AWS Certified Solutions Architect Associate", "DevOps", "Pass the AWS Certified Solutions Architect Associate Certification SAA-C03. Complete Amazon Web Services Cloud training!", "Intermediate", 27, "Stephane Maarek", "☁️", ["AWS", "Cloud", "DevOps", "Architecture"], "https://youtube.com/results?search_query=aws+certified+solutions+architect", "https://aws.amazon.com/architecture/"),
        ("Learn DevOps: CI/CD with Jenkins using Pipelines and Docker", "DevOps", "Learn how to build CI/CD pipelines with Jenkins, Docker, Terraform and Kubernetes.", "Advanced", 10, "Edward Viaene", "🚀", ["DevOps", "Jenkins", "CI/CD", "Docker"], "https://youtube.com/results?search_query=jenkins+cicd+pipeline", "https://www.jenkins.io/doc/"),
        ("Terraform for AWS - Beginner to Advanced", "DevOps", "Master HashiCorp Terraform to provision AWS infrastructure as code.", "Intermediate", 12, "Zeal Vora", "🏗️", ["Terraform", "AWS", "Infrastructure as Code", "DevOps"], "https://youtube.com/results?search_query=terraform+tutorial", "https://developer.hashicorp.com/terraform/docs"),
        ("Kubernetes for the Absolute Beginners - Hands-on", "DevOps", "Learn Kubernetes in simple, easy and fun way with hands-on coding exercises.", "Beginner", 6, "Mumshad Mannambeth", "☸️", ["Kubernetes", "DevOps", "Containers"], "https://youtube.com/results?search_query=kubernetes+for+beginners", "https://kubernetes.io/docs/home/"),

        # Mobile
        ("The Complete Android 14 & Kotlin Development Masterclass", "Mobile", "Learn Android 14 development with Kotlin, Jetpack Compose, Room, MVVM, and build real-world apps.", "Beginner", 45, "Denis Panjuta", "📱", ["Android", "Kotlin", "Mobile", "Jetpack Compose"], "https://youtube.com/results?search_query=android+kotlin+tutorial", "https://developer.android.com/docs"),
        ("iOS & Swift - The Complete iOS App Development Bootcamp", "Mobile", "From Beginner to iOS App Developer with Just One Course! Fully Updated with a Comprehensive Module Dedicated to SwiftUI!", "Beginner", 60, "Dr. Angela Yu", "🍎", ["iOS", "Swift", "Mobile", "SwiftUI"], "https://youtube.com/results?search_query=swift+ios+tutorial", "https://developer.apple.com/documentation/"),
        ("React Native - The Practical Guide", "Mobile", "Use React Native and your React knowledge to build native iOS and Android Apps - incl. Push Notifications, Hooks, Redux", "Intermediate", 28, "Maximilian Schwarzmüller", "⚛️", ["React Native", "Mobile", "JavaScript", "Cross-Platform"], "https://youtube.com/results?search_query=react+native+tutorial", "https://reactnative.dev/docs/getting-started"),
        ("Flutter & Dart - The Complete Guide", "Mobile", "A Complete Guide to the Flutter SDK & Flutter Framework for building native iOS and Android apps", "Intermediate", 41, "Maximilian Schwarzmüller", "🦋", ["Flutter", "Dart", "Mobile", "Cross-Platform"], "https://youtube.com/results?search_query=flutter+tutorial", "https://docs.flutter.dev/"),

        # Cybersecurity
        ("Learn Ethical Hacking From Scratch", "Cybersecurity", "Become an ethical hacker that can hack computer systems like black hat hackers and secure them like security experts.", "Beginner", 16, "Zaid Sabih", "🕵️", ["Cybersecurity", "Ethical Hacking", "Security"], "https://youtube.com/results?search_query=ethical+hacking+tutorial", "https://www.owasp.org/"),
        ("CompTIA Security+ (SY0-701) Complete Course & Exam", "Cybersecurity", "Pass the CompTIA Security+ SY0-701 Exam on your first attempt! Covers all domains.", "Beginner", 24, "Jason Dion", "🛡️", ["Cybersecurity", "CompTIA", "Security+"], "https://youtube.com/results?search_query=comptia+security+plus", "https://www.comptia.org/certifications/security"),
        ("Practical Web Application Penetration Testing", "Cybersecurity", "Learn to discover and exploit vulnerabilities in web applications. Includes OWASP Top 10.", "Intermediate", 18, "Zaid Sabih", "🕸️", ["Cybersecurity", "Penetration Testing", "Web Security"], "https://youtube.com/results?search_query=web+app+pentesting", "https://portswigger.net/web-security"),
    ]

    for c in course_data:
        cursor.execute(
            """INSERT INTO courses
               (name, category, description, difficulty, duration_hours, instructor, emoji, tags, youtube_link, docs_link)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (c[0], c[1], c[2], c[3], c[4], c[5], c[6], json.dumps(c[7]), c[8], c[9])
        )

    # ─── 2. Seed Realistic Users (Personas) ───────────────────────────────────────
    # We create users with specific "skills" and preferences to make CF work beautifully.
    personas = [
        {"name": "Frontend Junior", "skills": ["HTML", "CSS", "JavaScript"], "color": "#facc15", "target_cats": ["Frontend"]},
        {"name": "React Pro", "skills": ["React", "JavaScript", "Frontend", "Next.js"], "color": "#60a5fa", "target_cats": ["Frontend"]},
        {"name": "Backend Node", "skills": ["Node.js", "Express", "Backend", "JavaScript"], "color": "#4ade80", "target_cats": ["Backend"]},
        {"name": "Python Dev", "skills": ["Python", "Django", "Backend", "SQL"], "color": "#f87171", "target_cats": ["Backend", "Data Science"]},
        {"name": "Data Analyst", "skills": ["Python", "Pandas", "SQL", "Data Analysis"], "color": "#c084fc", "target_cats": ["Data Science"]},
        {"name": "ML Engineer", "skills": ["Python", "Machine Learning", "Deep Learning", "AI"], "color": "#a78bfa", "target_cats": ["Data Science"]},
        {"name": "DevOps Engineer", "skills": ["AWS", "Docker", "Kubernetes", "DevOps", "CI/CD"], "color": "#f472b6", "target_cats": ["DevOps"]},
        {"name": "Cloud Architect", "skills": ["AWS", "Cloud", "Architecture", "Terraform"], "color": "#2dd4bf", "target_cats": ["DevOps"]},
        {"name": "iOS Dev", "skills": ["iOS", "Swift", "Mobile"], "color": "#9ca3af", "target_cats": ["Mobile"]},
        {"name": "Android Dev", "skills": ["Android", "Kotlin", "Mobile"], "color": "#a3e635", "target_cats": ["Mobile"]},
        {"name": "Cross Platform", "skills": ["React Native", "Flutter", "Mobile", "JavaScript"], "color": "#fb923c", "target_cats": ["Mobile", "Frontend"]},
        {"name": "Security Pro", "skills": ["Cybersecurity", "Ethical Hacking", "Security+"], "color": "#fbbf24", "target_cats": ["Cybersecurity"]},
        {"name": "Fullstack Java", "skills": ["Java", "Spring Boot", "Angular", "SQL"], "color": "#f87171", "target_cats": ["Backend", "Frontend"]},
        {"name": "Data Engineer", "skills": ["Data Engineering", "SQL", "Python", "Apache Spark"], "color": "#818cf8", "target_cats": ["Data Science"]},
    ]

    all_users = []
    # Create 3-4 users per persona
    for p in personas:
        for i in range(3):
            username = f"{p['name'].lower().replace(' ', '_')}_{i+1}"
            cursor.execute(
                "INSERT INTO users (username, password, full_name, avatar_color, skills) VALUES (?, ?, ?, ?, ?)",
                (username, hash_password("pass123"), f"{p['name']} {i+1}", p['color'], json.dumps(p['skills']))
            )
            user_id = cursor.lastrowid
            all_users.append({"id": user_id, "target_cats": p['target_cats']})

    # Also add the specific demo users you requested (Generic Indian names)
    demo_users = [
        ("rahul", "#6366f1", ["JavaScript", "React"], "Frontend"),
        ("priya", "#22d3ee", ["Python", "Data Science", "Machine Learning"], "Data Science"),
        ("amit", "#f59e0b", ["AWS", "Docker", "Kubernetes"], "DevOps"),
        ("neha", "#10B981", ["Node.js", "Express", "MongoDB"], "Backend"),
        ("vikram", "#EC4899", ["Java", "Spring Boot", "SQL"], "Backend"),
        ("sneha", "#8B5CF6", ["HTML", "CSS", "UI/UX"], "Frontend"),
        ("karan", "#F43F5E", ["Cybersecurity", "Ethical Hacking"], "Cybersecurity"),
        ("pooja", "#14B8A6", ["iOS", "Swift"], "Mobile")
    ]
    for u in demo_users:
        cursor.execute(
            "INSERT INTO users (username, password, full_name, avatar_color, skills) VALUES (?, ?, ?, ?, ?)",
            (u[0], hash_password(u[0]+"123"), u[0].capitalize(), u[1], json.dumps(u[2]))
        )
        all_users.append({"id": cursor.lastrowid, "target_cats": [u[3]]})


    # ─── 3. Seed Realistic Interactions ───────────────────────────────────────────
    # Users rate courses primarily within their target categories, plus some random exploration
    conn.commit()
    courses = cursor.execute("SELECT id, category FROM courses").fetchall()
    course_by_cat = {}
    for c in courses:
        if c['category'] not in course_by_cat:
            course_by_cat[c['category']] = []
        course_by_cat[c['category']].append(c['id'])

    base_time = datetime.now() - timedelta(days=180)
    interaction_count = 0

    for u in all_users:
        # Rate 5-15 courses
        num_ratings = random.randint(5, 15)
        rated = set()
        for _ in range(num_ratings):
            # 80% chance to pick from target categories, 20% random
            if random.random() < 0.8:
                cat = random.choice(u['target_cats'])
                cid = random.choice(course_by_cat[cat])
            else:
                cat = random.choice(list(course_by_cat.keys()))
                cid = random.choice(course_by_cat[cat])

            if cid not in rated:
                rated.add(cid)
                # Ratings are generally positive for target categories, mixed for random
                base_rating = random.uniform(4.0, 5.0) if random.random() < 0.8 else random.uniform(2.0, 4.0)
                rating = min(5.0, max(1.0, round(base_rating, 1)))
                ts = base_time + timedelta(days=random.randint(0, 180))

                cursor.execute(
                    "INSERT INTO interactions (user_id, course_id, rating, timestamp) VALUES (?, ?, ?, ?)",
                    (u['id'], cid, rating, ts.strftime('%Y-%m-%d %H:%M:%S'))
                )
                interaction_count += 1

    # Update aggregate stats for courses
    cursor.execute('''
        UPDATE courses SET
            avg_rating = (SELECT ROUND(AVG(rating),1) FROM interactions WHERE course_id = courses.id),
            rating_count = (SELECT COUNT(*) FROM interactions WHERE course_id = courses.id)
        WHERE id IN (SELECT DISTINCT course_id FROM interactions)
    ''')

    conn.commit()
    conn.close()
    print("Database initialized and seeded successfully with realistic dataset!")

if __name__ == "__main__":
    init_db()

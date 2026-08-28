```markdown
# 🍿 StreamPick — JioHotstar Edition

An interactive, desktop streaming interface built with **CustomTkinter** and powered by a **Content-Based Machine Learning Engine**. 

Designed as a showcase for vector-based recommendation algorithms, StreamPick features dynamic media poster grids, real-time multi-language localization (English, Kannada, Hindi), video trailer integration, live search, dynamic promotional banners, and local user taste profile persistence.

---

## 📸 Overview & Key Highlights

* **Content-Based ML Engine:** Calculates item similarities from scratch using **Cosine Similarity** over 4D feature vectors without relying on heavy external ML frameworks.
* **Multi-Language Support:** On-the-fly UI and title translation switching across **English**, **Kannada (ಕನ್ನಡ)**, and **Hindi (हिंदी)**.
* **Modern Desktop Interface:** OTT-inspired dark-mode theme with visual glow-cards, smooth layouts, and live search filtering.
* **User Session Persistence:** Built-in account creation and login using **salted SHA-256 password hashing**, saving user taste vectors to local JSON storage.

---

## 🛠️ Engineering & Architecture

### 1. Recommendation Mathematics
Every media item across categories (Movies, Sports, Kids, Adult) is mapped to a feature vector $\vec{v} \in \mathbb{R}^4$. 

When a user likes items, the system computes a **Learned User Profile Vector** ($\vec{u}$) by taking the average vector of all liked titles within that category:

$$\vec{u} = \frac{1}{N} \sum_{i=1}^{N} \vec{v}_i$$

Unseen items are evaluated against the profile vector using **Cosine Similarity**:

$$\text{Similarity}(\vec{u}, \vec{w}) = \frac{\vec{u} \cdot \vec{w}}{\Vert{}\vec{u}\Vert{} \Vert{}\vec{w}\Vert{}}$$

Items with the highest similarity scores are converted into percentage matches and presented to the user.

### 2. Cold-Start Handling
If no items have been liked in a selected category, the algorithm falls back to a **Catalog Baseline Vector** (the mean feature vector of all available items in that category) to provide balanced initial recommendations.

---

## 📂 Project Structure

```text
.
├── recommender_gui.py   # Main CustomTkinter app source code
├── users_db.json        # Persistent local database (user profiles & taste vectors)
└── README.md            # Project documentation

```

---

## ⚡ Setup & Execution

### Prerequisites

* Python **3.8+** installed.

### Dependencies

Install the required packages via `pip`:

```bash
pip install customtkinter numpy

```

### Running the App

Execute the main Python script from your terminal:

```bash
python recommender_gui.py

```

---

## 🎨 Catalog Categories Included

* 🎬 **Movies**: Action, Romance, Comedy, Thrillers (*Die Hard, Inception, Kantara, RRR*)
* 🏅 **Sports**: Cricket, Football, High-Speed Racing, Kabaddi (*IPL Cricket, Formula 1, Pro Kabaddi*)
* 🧸 **Kids**: Fantasy, Adventure, Animation (*Chhota Bheem, Frozen, Pokemon, Motu Patlu*)
* 🎭 **Adult / Drama**: Crime Thrillers, Mystery, Suspense (*Breaking Bad, Sacred Games, Stranger Things*)

---

## 📌 Project Purpose

This project was built to demonstrate core engineering concepts:

1. **Vector Space Modeling** for lightweight recommendation systems.
2. **GUI State Management** and multi-language dictionary mapping.
3. **Data Security Principles** using salted hashing for user authentication.

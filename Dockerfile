# Base image
FROM python:3.10-slim

# rebuild trigger

# HuggingFace requires a non-root user
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH"

# Working directory inside the container
WORKDIR /home/user/app

# Copy backend code
COPY --chown=user backend ./backend

# Install Python dependencies
RUN pip install --no-cache-dir -r backend/requirements.txt

# HuggingFace requires the app to run on port 7860
ENV PORT=7860

# The dataset is already included inside backend/dataset
EXPOSE 7860

# Start the Flask app
CMD ["python", "backend/app.py"]

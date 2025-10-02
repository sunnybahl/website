FROM alpine:3.18

# Install Ansible and dependencies
RUN apk add --no-cache \
    ansible \
    python3 \
    py3-pip \
    curl \
    jq \
    && pip3 install hvac requests

# Set working directory
WORKDIR /ansible

# Copy Ansible files
COPY . .

# Make scripts executable
RUN chmod +x scripts/*.sh

# Default command
CMD ["/bin/sh"]

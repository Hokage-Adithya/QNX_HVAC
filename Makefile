# Makefile for SafeCabin QNX Project

# Compiler and flags
CC = qcc
CFLAGS = -Vgcc_ntox86_64 -Wall -O2 -g
LDFLAGS = -lm -lpthread

# Directories
SRCDIR = src
INCDIR = include
OBJDIR = obj
BINDIR = bin

# Target executable
TARGET = $(BINDIR)/radar_driver

# Source files
SOURCES = $(SRCDIR)/radar_driver.c \
          $(SRCDIR)/occupancy_detector.c \
          $(SRCDIR)/hvac_controller.c \
          $(SRCDIR)/hvac_actuator.c \
          $(SRCDIR)/gpio_control.c \
          $(SRCDIR)/security_demo.c

# Object files
OBJECTS = $(SOURCES:$(SRCDIR)/%.c=$(OBJDIR)/%.o)

# Header files
HEADERS = $(INCDIR)/common.h

# Default target
all: directories $(TARGET)

# Create directories
directories:
	@mkdir -p $(OBJDIR)
	@mkdir -p $(BINDIR)

# Link object files to create executable
$(TARGET): $(OBJECTS)
	@echo "Linking $(TARGET)..."
	$(CC) $(CFLAGS) $(OBJECTS) -o $(TARGET) $(LDFLAGS)
	@echo "✓ Build complete: $(TARGET)"

# Compile source files to object files
$(OBJDIR)/%.o: $(SRCDIR)/%.c $(HEADERS)
	@echo "Compiling $<..."
	$(CC) $(CFLAGS) -I$(INCDIR) -c $< -o $@

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	rm -rf $(OBJDIR) $(BINDIR)
	@echo "✓ Clean complete"

# Rebuild everything
rebuild: clean all

# Install to Raspberry Pi (example)
install: all
	@echo "Installing to Raspberry Pi..."
	scp $(TARGET) root@10.0.0.1:/root/safecabin/
	@echo "✓ Installation complete"

# Run on local QNX system
run: all
	@echo "Running SafeCabin..."
	sudo $(TARGET)

# Help
help:
	@echo "SafeCabin Makefile"
	@echo ""
	@echo "Available targets:"
	@echo "  all       - Build the project (default)"
	@echo "  clean     - Remove build artifacts"
	@echo "  rebuild   - Clean and build"
	@echo "  install   - Copy to Raspberry Pi"
	@echo "  run       - Build and run locally"
	@echo "  help      - Show this help message"

.PHONY: all directories clean rebuild install run help

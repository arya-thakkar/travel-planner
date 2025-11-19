import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import date
from django.db import models, connection

# --- Database Setup (Models) ---

# Check if Django is configured; configure it if not.
try:
    connection.ensure_connection()
except Exception:
    import os
    from django.conf import settings

    # Ensure settings are configured for the current session
    if not settings.configured:
        settings.configure(
            DATABASES={
                'default': {
                    'ENGINE': 'django.db.backends.sqlite3',
                    'NAME': 'travel_planner.sqlite3',
                }
            },
            INSTALLED_APPS=[
                'django.contrib.contenttypes', # Required for model features
                'django.contrib.auth',         # Required for model features
            ]
        )
        import django
        django.setup()


class Trip(models.Model):
    """
    Represents a single trip.
    """
    title = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()
    budget = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        # CRITICAL FIX: Explicitly declare the app_label
        app_label = 'travel_app'
    
    
    
    def get_status(self):
        today = date.today()
        if today < self.start_date:
            return "Upcoming"
        elif self.start_date <= today <= self.end_date:
            return "Current"
        else:
            return "Completed"

    def __str__(self):
        return f"{self.title} to {self.destination}"

class Activity(models.Model):
    """
    Represents an activity within a trip.
    """
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE)
    description = models.CharField(max_length=200)
    activity_date = models.DateField()
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    class Meta:
        app_label = 'travel_app'
        
        
    def __str__(self):
        return self.description

class Accommodation(models.Model):
    """
    Represents accommodation for a trip.
    """
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    check_in = models.DateField()
    check_out = models.DateField()
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        app_label = 'travel_app'


    def __str__(self):
        return self.name

class Expense(models.Model):
    """
    Represents a generic expense for a trip.
    """
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE)
    category = models.CharField(max_length=50) # e.g., Food, Transport, Shopping
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    expense_date = models.DateField()
    notes = models.TextField(blank=True, null=True)

    class Meta:
        app_label = 'travel_app'

    def __str__(self):
        return f"{self.category}: {self.amount}"

class Document(models.Model):
    """
    Represents important documents (e.g., tickets, passport scans).
    """
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE)
    doc_type = models.CharField(max_length=50)
    file_path = models.CharField(max_length=255) # Placeholder for file path

    class Meta:
        app_label = 'travel_app'

    def __str__(self):
        return self.doc_type

# --- Database Initialization ---

def initialize_database():
    """Ensures all necessary tables are created."""
    try:
        # Create tables if they don't exist
        with connection.schema_editor() as schema_editor:
            for model in [Trip, Activity, Accommodation, Expense, Document]:
                if model._meta.db_table not in connection.introspection.table_names():
                    schema_editor.create_model(model)
                    print(f"Database table for {model.__name__} created/checked.")
                else:
                    print(f"Database table for {model.__name__} created/checked.")

    except Exception as e:
        print(f"An error occurred during database initialization: {e}")
        # Re-raise the exception for debugging if necessary
        # raise

# --- Main Application ---

class TravelPlannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Travel Planner")
        self.root.geometry("1200x800")

        # --- Instance Variables ---
        self.current_trip = None
        self.setup_styles()

        # --- CRITICAL FIX: Ensure all UI components are created BEFORE data load ---
        self.create_ui() 
        
        # --- Data Load (AFTER UI creation) ---
        self.refresh_trips()
        self.populate_trip_combo()


    def setup_styles(self):
        """Sets up the custom styles for the application."""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure('TNotebook', tabposition='wn')
        self.style.configure('TNotebook.Tab', padding=[10, 5], font=('Arial', 10, 'bold'))
        self.style.configure('TLabel', font=('Arial', 10))
        self.style.configure('TButton', font=('Arial', 10, 'bold'), padding=6)
        self.style.configure('Header.TLabel', font=('Arial', 14, 'bold'))

    def create_ui(self):
        """Creates the main notebook and tabs."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(pady=10, padx=10, fill="both", expand=True)

        self.trip_tab = ttk.Frame(self.notebook)
        self.activity_tab = ttk.Frame(self.notebook)
        self.accommodation_tab = ttk.Frame(self.notebook)
        self.expense_tab = ttk.Frame(self.notebook)
        self.document_tab = ttk.Frame(self.notebook)

        self.notebook.add(self.trip_tab, text="✈️ Trips")
        self.notebook.add(self.activity_tab, text="🗺️ Activities")
        self.notebook.add(self.accommodation_tab, text="🏨 Accommodation")
        self.notebook.add(self.expense_tab, text="💰 Expenses")
        self.notebook.add(self.document_tab, text="📄 Documents")

        self.setup_trips_tab()
        self.setup_activities_tab()
        self.setup_accommodation_tab()
        self.setup_expenses_tab()
        self.setup_documents_tab()
    
    # --- Helper Methods ---

    def get_trip_options(self):
        """Returns a list of formatted trip strings for combo boxes."""
        return [f"{trip.id}: {trip.title}" for trip in Trip.objects.all()]

    def get_trip_id_from_combo(self, combo_value):
        """Extracts the trip ID from the combo box string."""
        try:
            return int(combo_value.split(':')[0])
        except (ValueError, IndexError):
            return None

    def populate_trip_combo(self):
        """Populates all trip selection combo boxes."""
        trip_options = self.get_trip_options()
        
        # Update combo boxes for other tabs
        if hasattr(self, 'activity_trip_combo'): # Check if widget exists
            self.activity_trip_combo['values'] = trip_options
            if trip_options and not self.activity_trip_combo.get():
                self.activity_trip_combo.set(trip_options[0])

        if hasattr(self, 'accommodation_trip_combo'): # Check if widget exists
            self.accommodation_trip_combo['values'] = trip_options
            if trip_options and not self.accommodation_trip_combo.get():
                self.accommodation_trip_combo.set(trip_options[0])

        if hasattr(self, 'expense_trip_combo'): # Check if widget exists
            self.expense_trip_combo['values'] = trip_options
            if trip_options and not self.expense_trip_combo.get():
                self.expense_trip_combo.set(trip_options[0])

        if hasattr(self, 'document_trip_combo'): # Check if widget exists
            self.document_trip_combo['values'] = trip_options
            if trip_options and not self.document_trip_combo.get():
                self.document_trip_combo.set(trip_options[0])

    # --- Trip Tab ---
    
    def setup_trips_tab(self):
        # ... (Trip tab setup code, unchanged) ...
        main_frame = ttk.Frame(self.trip_tab, padding="10 10 10 10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left Frame for Listbox
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(list_frame, text="Your Trips", style='Header.TLabel').pack(pady=5)
        
        # Listbox setup
        listbox_frame = ttk.Frame(list_frame)
        listbox_frame.pack(fill=tk.Y, expand=True)
        scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL)
        self.trips_listbox = tk.Listbox(listbox_frame, yscrollcommand=scrollbar.set, width=40, height=25)
        scrollbar.config(command=self.trips_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.trips_listbox.pack(side=tk.LEFT, fill=tk.Y, expand=True)
        self.trips_listbox.bind('<<ListboxSelect>>', self.display_trip_details)

        # Right Frame for Details/Form
        details_frame = ttk.Frame(main_frame)
        details_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(details_frame, text="Trip Details", style='Header.TLabel').pack(pady=5)
        
        # Trip Details Text Area
        self.trip_details = tk.Text(details_frame, wrap=tk.WORD, height=15, width=60)
        self.trip_details.pack(fill=tk.X, pady=5)
        self.trip_details.config(state=tk.DISABLED)

        # Form Frame
        form_frame = ttk.Frame(details_frame)
        form_frame.pack(fill=tk.X, pady=10)

        ttk.Label(form_frame, text="Title:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.title_entry = ttk.Entry(form_frame, width=30)
        self.title_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(form_frame, text="Destination:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.destination_entry = ttk.Entry(form_frame, width=30)
        self.destination_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(form_frame, text="Start Date (YYYY-MM-DD):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.start_date_entry = ttk.Entry(form_frame, width=30)
        self.start_date_entry.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(form_frame, text="End Date (YYYY-MM-DD):").grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        self.end_date_entry = ttk.Entry(form_frame, width=30)
        self.end_date_entry.grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(form_frame, text="Budget:").grid(row=4, column=0, sticky=tk.W, padx=5, pady=2)
        self.budget_entry = ttk.Entry(form_frame, width=30)
        self.budget_entry.grid(row=4, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(form_frame, text="Notes:").grid(row=5, column=0, sticky=tk.W, padx=5, pady=2)
        self.notes_entry = tk.Text(form_frame, wrap=tk.WORD, height=4, width=30)
        self.notes_entry.grid(row=5, column=1, sticky=tk.W, padx=5, pady=2)
        
        # Buttons
        button_frame = ttk.Frame(details_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Create Trip", command=self.create_trip).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Update Trip", command=self.update_trip).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Delete Trip", command=self.delete_trip).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear Form", command=self.clear_trip_form).pack(side=tk.LEFT, padx=5)


    def refresh_trips(self):
        """Loads trips from the database into the listbox."""
        self.trips_listbox.delete(0, tk.END)
        trips = Trip.objects.all().order_by('start_date')
        for i, trip in enumerate(trips):
            display = f"{trip.id}: {trip.title} ({trip.destination}) - {trip.get_status()}"
            self.trips_listbox.insert(tk.END, display)
        
        # --- FIX: Removed redundant/early call ---
        # self.populate_trip_combo() 
    
    # ... (Trip CRUD methods, unchanged) ...
    def create_trip(self):
        try:
            title = self.title_entry.get()
            destination = self.destination_entry.get()
            start_date_str = self.start_date_entry.get()
            end_date_str = self.end_date_entry.get()
            budget = self.budget_entry.get()
            notes = self.notes_entry.get("1.0", tk.END).strip()

            if not all([title, destination, start_date_str, end_date_str]):
                messagebox.showerror("Error", "Title, Destination, Start Date, and End Date are required.")
                return

            # Basic date validation (could be improved with try-except or specific library)
            start_dt = date.fromisoformat(start_date_str)
            end_dt = date.fromisoformat(end_date_str)

            if start_dt > end_dt:
                messagebox.showerror("Error", "Start date cannot be after end date.")
                return

            Trip.objects.create(
                title=title,
                destination=destination,
                start_date=start_dt,
                end_date=end_dt,
                budget=float(budget or 0.00),
                notes=notes
            )
            messagebox.showinfo("Success", "Trip created successfully.")
            self.refresh_trips()
            self.populate_trip_combo() # Update combos after a new trip is created
            self.clear_trip_form()
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or budget number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def display_trip_details(self, event):
        selection = self.trips_listbox.curselection()
        if not selection:
            return

        selected_item = self.trips_listbox.get(selection[0])
        trip_id = int(selected_item.split(':')[0])

        try:
            self.current_trip = Trip.objects.get(id=trip_id)
            
            # Populate form for potential update
            self.clear_trip_form()
            self.title_entry.insert(0, self.current_trip.title)
            self.destination_entry.insert(0, self.current_trip.destination)
            self.start_date_entry.insert(0, str(self.current_trip.start_date))
            self.end_date_entry.insert(0, str(self.current_trip.end_date))
            self.budget_entry.insert(0, str(self.current_trip.budget))
            self.notes_entry.insert("1.0", self.current_trip.notes)

            # Display details
            self.trip_details.config(state=tk.NORMAL)
            self.trip_details.delete("1.0", tk.END)
            details = (
                f"Title: {self.current_trip.title}\n"
                f"Destination: {self.current_trip.destination}\n"
                f"Dates: {self.current_trip.start_date} to {self.current_trip.end_date}\n"
                f"Status: {self.current_trip.get_status()}\n"
                f"Budget: ${self.current_trip.budget:.2f}\n"
                f"Notes: {self.current_trip.notes or 'None'}"
            )
            self.trip_details.insert(tk.END, details)
            self.trip_details.config(state=tk.DISABLED)

        except Trip.DoesNotExist:
            messagebox.showerror("Error", "Trip not found.")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def update_trip(self):
        if not self.current_trip:
            messagebox.showerror("Error", "Select a trip to update.")
            return

        try:
            self.current_trip.title = self.title_entry.get()
            self.current_trip.destination = self.destination_entry.get()
            
            start_date_str = self.start_date_entry.get()
            end_date_str = self.end_date_entry.get()
            budget = self.budget_entry.get()
            
            self.current_trip.start_date = date.fromisoformat(start_date_str)
            self.current_trip.end_date = date.fromisoformat(end_date_str)
            
            if self.current_trip.start_date > self.current_trip.end_date:
                messagebox.showerror("Error", "Start date cannot be after end date.")
                return

            self.current_trip.budget = float(budget or 0.00)
            self.current_trip.notes = self.notes_entry.get("1.0", tk.END).strip()
            
            self.current_trip.save()
            messagebox.showinfo("Success", "Trip updated successfully.")
            self.refresh_trips()
            self.populate_trip_combo() # Update combos after a trip is updated (title might change)
            self.clear_trip_form()
            self.current_trip = None # Clear current selection
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or budget number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def delete_trip(self):
        if not self.current_trip:
            messagebox.showerror("Error", "Select a trip to delete.")
            return

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{self.current_trip.title}'?"):
            try:
                self.current_trip.delete()
                messagebox.showinfo("Success", "Trip deleted successfully.")
                self.refresh_trips()
                self.populate_trip_combo() # Update combos after a trip is deleted
                self.clear_trip_form()
                self.current_trip = None
            except Exception as e:
                messagebox.showerror("Error", f"An unexpected error occurred during deletion: {e}")

    def clear_trip_form(self):
        self.title_entry.delete(0, tk.END)
        self.destination_entry.delete(0, tk.END)
        self.start_date_entry.delete(0, tk.END)
        self.end_date_entry.delete(0, tk.END)
        self.budget_entry.delete(0, tk.END)
        self.notes_entry.delete("1.0", tk.END)
        self.trip_details.config(state=tk.NORMAL)
        self.trip_details.delete("1.0", tk.END)
        self.trip_details.config(state=tk.DISABLED)
        self.current_trip = None

    # --- Activity Tab ---

    def setup_activities_tab(self):
        main_frame = ttk.Frame(self.activity_tab, padding="10 10 10 10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left Frame: Listbox
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(list_frame, text="Activities", style='Header.TLabel').pack(pady=5)
        
        # Trip Selector
        trip_selector_frame = ttk.Frame(list_frame)
        trip_selector_frame.pack(fill=tk.X, pady=5)
        ttk.Label(trip_selector_frame, text="Select Trip:").pack(side=tk.LEFT)
        self.activity_trip_combo = ttk.Combobox(trip_selector_frame, state="readonly", width=25)
        self.activity_trip_combo.pack(side=tk.LEFT, padx=5)
        self.activity_trip_combo.bind("<<ComboboxSelected>>", self.refresh_activities)

        # Listbox
        listbox_frame = ttk.Frame(list_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL)
        self.activities_listbox = tk.Listbox(listbox_frame, yscrollcommand=scrollbar.set, width=50)
        scrollbar.config(command=self.activities_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.activities_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.activities_listbox.bind('<<ListboxSelect>>', self.display_activity_details)

        # Right Frame: Form
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(form_frame, text="Activity Form", style='Header.TLabel').pack(pady=5)
        
        # Activity form details (using a separate frame for grid layout)
        activity_form_details = ttk.Frame(form_frame)
        activity_form_details.pack(fill=tk.X, pady=10)
        
        ttk.Label(activity_form_details, text="Description:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.activity_desc_entry = ttk.Entry(activity_form_details, width=40)
        self.activity_desc_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(activity_form_details, text="Date (YYYY-MM-DD):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.activity_date_entry = ttk.Entry(activity_form_details, width=40)
        self.activity_date_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(activity_form_details, text="Cost:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.activity_cost_entry = ttk.Entry(activity_form_details, width=40)
        self.activity_cost_entry.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)
        
        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Create Activity", command=self.create_activity).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Update Activity", command=self.update_activity).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Delete Activity", command=self.delete_activity).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear Form", command=self.clear_activity_form).pack(side=tk.LEFT, padx=5)
        
        # --- FIX: Removed redundant/early call ---
        # self.populate_trip_combo() 
        # The initial populate_trip_combo is now in __init__

    # ... (Activity CRUD methods, unchanged) ...
    def refresh_activities(self, event=None):
        self.activities_listbox.delete(0, tk.END)
        
        selected_trip_combo = self.activity_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            activities = Activity.objects.filter(trip=trip).order_by('activity_date')
            for activity in activities:
                display = f"{activity.id}: {activity.description} ({activity.activity_date}) - ${activity.cost:.2f}"
                self.activities_listbox.insert(tk.END, display)
        except Trip.DoesNotExist:
            pass # Trip not found (shouldn't happen if combo is populated correctly)
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred while refreshing activities: {e}")

    def create_activity(self):
        selected_trip_combo = self.activity_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            messagebox.showerror("Error", "Please select a trip first.")
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            description = self.activity_desc_entry.get()
            activity_date_str = self.activity_date_entry.get()
            cost = self.activity_cost_entry.get()

            if not all([description, activity_date_str]):
                messagebox.showerror("Error", "Description and Date are required.")
                return

            activity_date_dt = date.fromisoformat(activity_date_str)

            Activity.objects.create(
                trip=trip,
                description=description,
                activity_date=activity_date_dt,
                cost=float(cost or 0.00)
            )
            messagebox.showinfo("Success", "Activity created successfully.")
            self.refresh_activities()
            self.clear_activity_form()
            
        except Trip.DoesNotExist:
            messagebox.showerror("Error", "Selected Trip not found.")
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or cost number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")
            
    def display_activity_details(self, event):
        selection = self.activities_listbox.curselection()
        if not selection:
            self.clear_activity_form()
            self.current_activity = None
            return

        selected_item = self.activities_listbox.get(selection[0])
        activity_id = int(selected_item.split(':')[0])

        try:
            self.current_activity = Activity.objects.get(id=activity_id)
            
            # Populate form for potential update
            self.clear_activity_form(clear_combo=False) # Keep the trip combo selection
            self.activity_desc_entry.insert(0, self.current_activity.description)
            self.activity_date_entry.insert(0, str(self.current_activity.activity_date))
            self.activity_cost_entry.insert(0, str(self.current_activity.cost))
            
        except Activity.DoesNotExist:
            messagebox.showerror("Error", "Activity not found.")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def update_activity(self):
        if not hasattr(self, 'current_activity') or not self.current_activity:
            messagebox.showerror("Error", "Select an activity to update.")
            return

        try:
            description = self.activity_desc_entry.get()
            activity_date_str = self.activity_date_entry.get()
            cost = self.activity_cost_entry.get()

            if not all([description, activity_date_str]):
                messagebox.showerror("Error", "Description and Date are required.")
                return

            self.current_activity.description = description
            self.current_activity.activity_date = date.fromisoformat(activity_date_str)
            self.current_activity.cost = float(cost or 0.00)
            
            self.current_activity.save()
            messagebox.showinfo("Success", "Activity updated successfully.")
            self.refresh_activities()
            self.clear_activity_form()
            self.current_activity = None
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or cost number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def delete_activity(self):
        if not hasattr(self, 'current_activity') or not self.current_activity:
            messagebox.showerror("Error", "Select an activity to delete.")
            return

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{self.current_activity.description}'?"):
            try:
                self.current_activity.delete()
                messagebox.showinfo("Success", "Activity deleted successfully.")
                self.refresh_activities()
                self.clear_activity_form()
                self.current_activity = None
            except Exception as e:
                messagebox.showerror("Error", f"An unexpected error occurred during deletion: {e}")

    def clear_activity_form(self, clear_combo=True):
        self.activity_desc_entry.delete(0, tk.END)
        self.activity_date_entry.delete(0, tk.END)
        self.activity_cost_entry.delete(0, tk.END)
        if clear_combo:
            self.activity_trip_combo.set("")
        if hasattr(self, 'current_activity'):
            self.current_activity = None


    # --- Accommodation Tab ---

    def setup_accommodation_tab(self):
        main_frame = ttk.Frame(self.accommodation_tab, padding="10 10 10 10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left Frame: Listbox
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(list_frame, text="Accommodation", style='Header.TLabel').pack(pady=5)
        
        # Trip Selector
        trip_selector_frame = ttk.Frame(list_frame)
        trip_selector_frame.pack(fill=tk.X, pady=5)
        ttk.Label(trip_selector_frame, text="Select Trip:").pack(side=tk.LEFT)
        self.accommodation_trip_combo = ttk.Combobox(trip_selector_frame, state="readonly", width=25)
        self.accommodation_trip_combo.pack(side=tk.LEFT, padx=5)
        self.accommodation_trip_combo.bind("<<ComboboxSelected>>", self.refresh_accommodation)

        # Listbox
        listbox_frame = ttk.Frame(list_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL)
        self.accommodation_listbox = tk.Listbox(listbox_frame, yscrollcommand=scrollbar.set, width=50)
        scrollbar.config(command=self.accommodation_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.accommodation_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.accommodation_listbox.bind('<<ListboxSelect>>', self.display_accommodation_details)
        
        # Right Frame: Form
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(form_frame, text="Accommodation Form", style='Header.TLabel').pack(pady=5)
        
        # Accommodation form details (using a separate frame for grid layout)
        acc_form_details = ttk.Frame(form_frame)
        acc_form_details.pack(fill=tk.X, pady=10)
        
        ttk.Label(acc_form_details, text="Name:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.accommodation_name_entry = ttk.Entry(acc_form_details, width=40)
        self.accommodation_name_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(acc_form_details, text="Check-In (YYYY-MM-DD):").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.accommodation_checkin_entry = ttk.Entry(acc_form_details, width=40)
        self.accommodation_checkin_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(acc_form_details, text="Check-Out (YYYY-MM-DD):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.accommodation_checkout_entry = ttk.Entry(acc_form_details, width=40)
        self.accommodation_checkout_entry.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(acc_form_details, text="Cost:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        self.accommodation_cost_entry = ttk.Entry(acc_form_details, width=40)
        self.accommodation_cost_entry.grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(acc_form_details, text="Notes:").grid(row=4, column=0, sticky=tk.W, padx=5, pady=2)
        self.accommodation_notes_entry = tk.Text(acc_form_details, wrap=tk.WORD, height=4, width=30)
        self.accommodation_notes_entry.grid(row=4, column=1, sticky=tk.W, padx=5, pady=2)
        
        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Create Accommodation", command=self.create_accommodation).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Update Accommodation", command=self.update_accommodation).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Delete Accommodation", command=self.delete_accommodation).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear Form", command=self.clear_accommodation_form).pack(side=tk.LEFT, padx=5)
        
        # --- FIX: Removed redundant/early call ---
        # self.populate_trip_combo() 
        
    # ... (Accommodation CRUD methods, unchanged) ...
    def refresh_accommodation(self, event=None):
        self.accommodation_listbox.delete(0, tk.END)
        
        selected_trip_combo = self.accommodation_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            accommodations = Accommodation.objects.filter(trip=trip).order_by('check_in')
            for acc in accommodations:
                display = f"{acc.id}: {acc.name} ({acc.check_in} to {acc.check_out}) - ${acc.cost:.2f}"
                self.accommodation_listbox.insert(tk.END, display)
        except Trip.DoesNotExist:
            pass
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred while refreshing accommodation: {e}")

    def create_accommodation(self):
        selected_trip_combo = self.accommodation_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            messagebox.showerror("Error", "Please select a trip first.")
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            name = self.accommodation_name_entry.get()
            check_in_str = self.accommodation_checkin_entry.get()
            check_out_str = self.accommodation_checkout_entry.get()
            cost = self.accommodation_cost_entry.get()
            notes = self.accommodation_notes_entry.get("1.0", tk.END).strip()

            if not all([name, check_in_str, check_out_str]):
                messagebox.showerror("Error", "Name, Check-In, and Check-Out dates are required.")
                return

            check_in_dt = date.fromisoformat(check_in_str)
            check_out_dt = date.fromisoformat(check_out_str)
            
            if check_in_dt > check_out_dt:
                messagebox.showerror("Error", "Check-In date cannot be after Check-Out date.")
                return

            Accommodation.objects.create(
                trip=trip,
                name=name,
                check_in=check_in_dt,
                check_out=check_out_dt,
                cost=float(cost or 0.00),
                notes=notes
            )
            messagebox.showinfo("Success", "Accommodation created successfully.")
            self.refresh_accommodation()
            self.clear_accommodation_form()
            
        except Trip.DoesNotExist:
            messagebox.showerror("Error", "Selected Trip not found.")
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or cost number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def display_accommodation_details(self, event):
        selection = self.accommodation_listbox.curselection()
        if not selection:
            self.clear_accommodation_form()
            self.current_accommodation = None
            return

        selected_item = self.accommodation_listbox.get(selection[0])
        acc_id = int(selected_item.split(':')[0])

        try:
            self.current_accommodation = Accommodation.objects.get(id=acc_id)
            
            # Populate form for potential update
            self.clear_accommodation_form(clear_combo=False) # Keep the trip combo selection
            self.accommodation_name_entry.insert(0, self.current_accommodation.name)
            self.accommodation_checkin_entry.insert(0, str(self.current_accommodation.check_in))
            self.accommodation_checkout_entry.insert(0, str(self.current_accommodation.check_out))
            self.accommodation_cost_entry.insert(0, str(self.current_accommodation.cost))
            self.accommodation_notes_entry.insert("1.0", self.current_accommodation.notes)
            
        except Accommodation.DoesNotExist:
            messagebox.showerror("Error", "Accommodation not found.")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def update_accommodation(self):
        if not hasattr(self, 'current_accommodation') or not self.current_accommodation:
            messagebox.showerror("Error", "Select an accommodation entry to update.")
            return

        try:
            name = self.accommodation_name_entry.get()
            check_in_str = self.accommodation_checkin_entry.get()
            check_out_str = self.accommodation_checkout_entry.get()
            cost = self.accommodation_cost_entry.get()
            notes = self.accommodation_notes_entry.get("1.0", tk.END).strip()

            if not all([name, check_in_str, check_out_str]):
                messagebox.showerror("Error", "Name, Check-In, and Check-Out dates are required.")
                return

            self.current_accommodation.name = name
            self.current_accommodation.check_in = date.fromisoformat(check_in_str)
            self.current_accommodation.check_out = date.fromisoformat(check_out_str)
            
            if self.current_accommodation.check_in > self.current_accommodation.check_out:
                messagebox.showerror("Error", "Check-In date cannot be after Check-Out date.")
                return

            self.current_accommodation.cost = float(cost or 0.00)
            self.current_accommodation.notes = notes
            
            self.current_accommodation.save()
            messagebox.showinfo("Success", "Accommodation updated successfully.")
            self.refresh_accommodation()
            self.clear_accommodation_form()
            self.current_accommodation = None
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or cost number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def delete_accommodation(self):
        if not hasattr(self, 'current_accommodation') or not self.current_accommodation:
            messagebox.showerror("Error", "Select an accommodation entry to delete.")
            return

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{self.current_accommodation.name}'?"):
            try:
                self.current_accommodation.delete()
                messagebox.showinfo("Success", "Accommodation deleted successfully.")
                self.refresh_accommodation()
                self.clear_accommodation_form()
                self.current_accommodation = None
            except Exception as e:
                messagebox.showerror("Error", f"An unexpected error occurred during deletion: {e}")

    def clear_accommodation_form(self, clear_combo=True):
        self.accommodation_name_entry.delete(0, tk.END)
        self.accommodation_checkin_entry.delete(0, tk.END)
        self.accommodation_checkout_entry.delete(0, tk.END)
        self.accommodation_cost_entry.delete(0, tk.END)
        self.accommodation_notes_entry.delete("1.0", tk.END)
        if clear_combo:
            self.accommodation_trip_combo.set("")
        if hasattr(self, 'current_accommodation'):
            self.current_accommodation = None


    # --- Expense Tab ---

    def setup_expenses_tab(self):
        main_frame = ttk.Frame(self.expense_tab, padding="10 10 10 10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left Frame: Listbox
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(list_frame, text="Expenses", style='Header.TLabel').pack(pady=5)
        
        # Trip Selector
        trip_selector_frame = ttk.Frame(list_frame)
        trip_selector_frame.pack(fill=tk.X, pady=5)
        ttk.Label(trip_selector_frame, text="Select Trip:").pack(side=tk.LEFT)
        self.expense_trip_combo = ttk.Combobox(trip_selector_frame, state="readonly", width=25)
        self.expense_trip_combo.pack(side=tk.LEFT, padx=5)
        self.expense_trip_combo.bind("<<ComboboxSelected>>", self.refresh_expenses)

        # Listbox
        listbox_frame = ttk.Frame(list_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL)
        self.expenses_listbox = tk.Listbox(listbox_frame, yscrollcommand=scrollbar.set, width=50)
        scrollbar.config(command=self.expenses_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.expenses_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.expenses_listbox.bind('<<ListboxSelect>>', self.display_expense_details)
        
        # Right Frame: Form
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(form_frame, text="Expense Form", style='Header.TLabel').pack(pady=5)
        
        # Expense form details (using a separate frame for grid layout)
        expense_form_details = ttk.Frame(form_frame)
        expense_form_details.pack(fill=tk.X, pady=10)
        
        ttk.Label(expense_form_details, text="Category:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.expense_category_entry = ttk.Entry(expense_form_details, width=40)
        self.expense_category_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(expense_form_details, text="Amount:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.expense_amount_entry = ttk.Entry(expense_form_details, width=40)
        self.expense_amount_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(expense_form_details, text="Date (YYYY-MM-DD):").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        self.expense_date_entry = ttk.Entry(expense_form_details, width=40)
        self.expense_date_entry.grid(row=2, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(expense_form_details, text="Notes:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        self.expense_notes_entry = tk.Text(expense_form_details, wrap=tk.WORD, height=4, width=30)
        self.expense_notes_entry.grid(row=3, column=1, sticky=tk.W, padx=5, pady=2)
        
        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Create Expense", command=self.create_expense).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Update Expense", command=self.update_expense).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Delete Expense", command=self.delete_expense).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear Form", command=self.clear_expense_form).pack(side=tk.LEFT, padx=5)
        
        # --- FIX: Removed redundant/early call ---
        # self.populate_trip_combo() 

    # ... (Expense CRUD methods, unchanged) ...
    def refresh_expenses(self, event=None):
        self.expenses_listbox.delete(0, tk.END)
        
        selected_trip_combo = self.expense_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            expenses = Expense.objects.filter(trip=trip).order_by('expense_date')
            for expense in expenses:
                display = f"{expense.id}: {expense.category} - ${expense.amount:.2f} ({expense.expense_date})"
                self.expenses_listbox.insert(tk.END, display)
        except Trip.DoesNotExist:
            pass
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred while refreshing expenses: {e}")

    def create_expense(self):
        selected_trip_combo = self.expense_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            messagebox.showerror("Error", "Please select a trip first.")
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            category = self.expense_category_entry.get()
            amount = self.expense_amount_entry.get()
            expense_date_str = self.expense_date_entry.get()
            notes = self.expense_notes_entry.get("1.0", tk.END).strip()

            if not all([category, amount, expense_date_str]):
                messagebox.showerror("Error", "Category, Amount, and Date are required.")
                return

            expense_date_dt = date.fromisoformat(expense_date_str)
            
            Expense.objects.create(
                trip=trip,
                category=category,
                amount=float(amount),
                expense_date=expense_date_dt,
                notes=notes
            )
            messagebox.showinfo("Success", "Expense created successfully.")
            self.refresh_expenses()
            self.clear_expense_form()
            
        except Trip.DoesNotExist:
            messagebox.showerror("Error", "Selected Trip not found.")
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or amount number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def display_expense_details(self, event):
        selection = self.expenses_listbox.curselection()
        if not selection:
            self.clear_expense_form()
            self.current_expense = None
            return

        selected_item = self.expenses_listbox.get(selection[0])
        expense_id = int(selected_item.split(':')[0])

        try:
            self.current_expense = Expense.objects.get(id=expense_id)
            
            # Populate form for potential update
            self.clear_expense_form(clear_combo=False) # Keep the trip combo selection
            self.expense_category_entry.insert(0, self.current_expense.category)
            self.expense_amount_entry.insert(0, str(self.current_expense.amount))
            self.expense_date_entry.insert(0, str(self.current_expense.expense_date))
            self.expense_notes_entry.insert("1.0", self.current_expense.notes)
            
        except Expense.DoesNotExist:
            messagebox.showerror("Error", "Expense not found.")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def update_expense(self):
        if not hasattr(self, 'current_expense') or not self.current_expense:
            messagebox.showerror("Error", "Select an expense entry to update.")
            return

        try:
            category = self.expense_category_entry.get()
            amount = self.expense_amount_entry.get()
            expense_date_str = self.expense_date_entry.get()
            notes = self.expense_notes_entry.get("1.0", tk.END).strip()

            if not all([category, amount, expense_date_str]):
                messagebox.showerror("Error", "Category, Amount, and Date are required.")
                return

            self.current_expense.category = category
            self.current_expense.amount = float(amount)
            self.current_expense.expense_date = date.fromisoformat(expense_date_str)
            self.current_expense.notes = notes
            
            self.current_expense.save()
            messagebox.showinfo("Success", "Expense updated successfully.")
            self.refresh_expenses()
            self.clear_expense_form()
            self.current_expense = None
            
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: Check date format (YYYY-MM-DD) or amount number. Details: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def delete_expense(self):
        if not hasattr(self, 'current_expense') or not self.current_expense:
            messagebox.showerror("Error", "Select an expense entry to delete.")
            return

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{self.current_expense.category}'?"):
            try:
                self.current_expense.delete()
                messagebox.showinfo("Success", "Expense deleted successfully.")
                self.refresh_expenses()
                self.clear_expense_form()
                self.current_expense = None
            except Exception as e:
                messagebox.showerror("Error", f"An unexpected error occurred during deletion: {e}")

    def clear_expense_form(self, clear_combo=True):
        self.expense_category_entry.delete(0, tk.END)
        self.expense_amount_entry.delete(0, tk.END)
        self.expense_date_entry.delete(0, tk.END)
        self.expense_notes_entry.delete("1.0", tk.END)
        if clear_combo:
            self.expense_trip_combo.set("")
        if hasattr(self, 'current_expense'):
            self.current_expense = None

    # --- Document Tab ---

    def setup_documents_tab(self):
        main_frame = ttk.Frame(self.document_tab, padding="10 10 10 10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Left Frame: Listbox
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        ttk.Label(list_frame, text="Documents", style='Header.TLabel').pack(pady=5)
        
        # Trip Selector
        trip_selector_frame = ttk.Frame(list_frame)
        trip_selector_frame.pack(fill=tk.X, pady=5)
        ttk.Label(trip_selector_frame, text="Select Trip:").pack(side=tk.LEFT)
        self.document_trip_combo = ttk.Combobox(trip_selector_frame, state="readonly", width=25)
        self.document_trip_combo.pack(side=tk.LEFT, padx=5)
        self.document_trip_combo.bind("<<ComboboxSelected>>", self.refresh_documents)

        # Listbox
        listbox_frame = ttk.Frame(list_frame)
        listbox_frame.pack(fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL)
        self.documents_listbox = tk.Listbox(listbox_frame, yscrollcommand=scrollbar.set, width=50)
        scrollbar.config(command=self.documents_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.documents_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.documents_listbox.bind('<<ListboxSelect>>', self.display_document_details)
        
        # Right Frame: Form
        form_frame = ttk.Frame(main_frame)
        form_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(form_frame, text="Document Form", style='Header.TLabel').pack(pady=5)
        
        # Document form details (using a separate frame for grid layout)
        doc_form_details = ttk.Frame(form_frame)
        doc_form_details.pack(fill=tk.X, pady=10)
        
        ttk.Label(doc_form_details, text="Document Type:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.document_type_entry = ttk.Entry(doc_form_details, width=40)
        self.document_type_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=2)

        ttk.Label(doc_form_details, text="File Path:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.document_path_entry = ttk.Entry(doc_form_details, width=40)
        self.document_path_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)

        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="Create Document", command=self.create_document).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Update Document", command=self.update_document).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Delete Document", command=self.delete_document).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Clear Form", command=self.clear_document_form).pack(side=tk.LEFT, padx=5)
        
        # --- FIX: Removed redundant/early call ---
        # self.populate_trip_combo() 

    # ... (Document CRUD methods, unchanged) ...
    def refresh_documents(self, event=None):
        self.documents_listbox.delete(0, tk.END)
        
        selected_trip_combo = self.document_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            documents = Document.objects.filter(trip=trip).order_by('doc_type')
            for doc in documents:
                display = f"{doc.id}: {doc.doc_type} -> {doc.file_path}"
                self.documents_listbox.insert(tk.END, display)
        except Trip.DoesNotExist:
            pass
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred while refreshing documents: {e}")

    def create_document(self):
        selected_trip_combo = self.document_trip_combo.get()
        trip_id = self.get_trip_id_from_combo(selected_trip_combo)

        if not trip_id:
            messagebox.showerror("Error", "Please select a trip first.")
            return

        try:
            trip = Trip.objects.get(id=trip_id)
            doc_type = self.document_type_entry.get()
            file_path = self.document_path_entry.get()

            if not all([doc_type, file_path]):
                messagebox.showerror("Error", "Document Type and File Path are required.")
                return

            Document.objects.create(
                trip=trip,
                doc_type=doc_type,
                file_path=file_path
            )
            messagebox.showinfo("Success", "Document created successfully.")
            self.refresh_documents()
            self.clear_document_form()
            
        except Trip.DoesNotExist:
            messagebox.showerror("Error", "Selected Trip not found.")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def display_document_details(self, event):
        selection = self.documents_listbox.curselection()
        if not selection:
            self.clear_document_form()
            self.current_document = None
            return

        selected_item = self.documents_listbox.get(selection[0])
        doc_id = int(selected_item.split(':')[0])

        try:
            self.current_document = Document.objects.get(id=doc_id)
            
            # Populate form for potential update
            self.clear_document_form(clear_combo=False) # Keep the trip combo selection
            self.document_type_entry.insert(0, self.current_document.doc_type)
            self.document_path_entry.insert(0, self.current_document.file_path)
            
        except Document.DoesNotExist:
            messagebox.showerror("Error", "Document not found.")
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def update_document(self):
        if not hasattr(self, 'current_document') or not self.current_document:
            messagebox.showerror("Error", "Select a document entry to update.")
            return

        try:
            doc_type = self.document_type_entry.get()
            file_path = self.document_path_entry.get()

            if not all([doc_type, file_path]):
                messagebox.showerror("Error", "Document Type and File Path are required.")
                return

            self.current_document.doc_type = doc_type
            self.current_document.file_path = file_path
            
            self.current_document.save()
            messagebox.showinfo("Success", "Document updated successfully.")
            self.refresh_documents()
            self.clear_document_form()
            self.current_document = None
            
        except Exception as e:
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

    def delete_document(self):
        if not hasattr(self, 'current_document') or not self.current_document:
            messagebox.showerror("Error", "Select a document entry to delete.")
            return

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{self.current_document.doc_type}'?"):
            try:
                self.current_document.delete()
                messagebox.showinfo("Success", "Document deleted successfully.")
                self.refresh_documents()
                self.clear_document_form()
                self.current_document = None
            except Exception as e:
                messagebox.showerror("Error", f"An unexpected error occurred during deletion: {e}")

    def clear_document_form(self, clear_combo=True):
        self.document_type_entry.delete(0, tk.END)
        self.document_path_entry.delete(0, tk.END)
        if clear_combo:
            self.document_trip_combo.set("")
        if hasattr(self, 'current_document'):
            self.current_document = None

# --- Application Entry Point ---

if __name__ == '__main__':
    try:
        initialize_database()
        root = tk.Tk()
        app = TravelPlannerApp(root)
        root.mainloop()
    except Exception as e:
        # Catch any remaining exceptions that might happen during startup
        print(f"An unexpected error occurred: {e}")
# Install required packages (run this in VS Code terminal)
# pip install PyPDF2 python-dateutil google-api-python-client google-auth-httplib2 google-auth-oauthlib

# Import necessary libraries
import os
import re
import shutil
import tempfile
from datetime import datetime
from PyPDF2 import PdfReader
from dateutil import parser
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from pathlib import Path
import sys

# Try to import tkinter, but provide fallback if not available
try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    print("⚠️  Tkinter not available - using console mode only")

class PDFProcessor:
    def __init__(self):
        # Initialize the PDF processor class
        self.drive_service = None
        self.temp_dir = tempfile.mkdtemp()
        
        # Google Drive API scopes - using broader scope for proper access
        self.SCOPES = ['https://www.googleapis.com/auth/drive']
        
        # Token file for storing credentials
        self.token_file = 'token.json'
        self.credentials_file = 'credentials.json'

    def authenticate_drive(self):
        """Authenticate and initialize Google Drive API service for VS Code"""
        try:
            creds = None
            
            # Check if we have existing tokens
            if os.path.exists(self.token_file):
                creds = Credentials.from_authorized_user_file(self.token_file, self.SCOPES)
            
            # If there are no (valid) credentials available, let the user log in.
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not os.path.exists(self.credentials_file):
                        print("❌ credentials.json file not found.")
                        print("📝 Please follow these steps to set up Google Drive API:")
                        print("1. Go to https://console.cloud.google.com/")
                        print("2. Create a new project or select existing one")
                        print("3. Enable Google Drive API")
                        print("4. Create OAuth 2.0 credentials (Desktop application)")
                        print("5. Download the credentials and save as 'credentials.json' in this directory")
                        return False
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_file, self.SCOPES)
                    creds = flow.run_local_server(port=0)
                
                # Save the credentials for the next run
                with open(self.token_file, 'w') as token:
                    token.write(creds.to_json())

            # Build the service
            self.drive_service = build('drive', 'v3', credentials=creds)
            print("✅ Google Drive authentication successful")
            return True

        except Exception as e:
            print(f"❌ Google Drive authentication failed: {e}")
            return False

    def select_files_console(self):
        """Select files using console input as fallback"""
        print("\n📁 Console File Selection")
        print("=" * 40)
        print("1. Enter full path to a PDF file")
        print("2. Enter path to a folder containing PDF files")
        print("3. Use current directory")
        
        choice = input("\nChoose option (1, 2, or 3): ").strip()
        
        if choice == "1":
            file_path = input("Enter full path to PDF file: ").strip()
            if not os.path.exists(file_path):
                print("❌ File not found")
                return None
            
            # Create directory and copy file
            upload_dir = os.path.join(self.temp_dir, "selected_pdfs")
            os.makedirs(upload_dir, exist_ok=True)
            filename = os.path.basename(file_path)
            dest_path = os.path.join(upload_dir, filename)
            shutil.copy2(file_path, dest_path)
            print(f"✅ Added: {filename}")
            return upload_dir
            
        elif choice == "2":
            folder_path = input("Enter path to folder: ").strip()
            if not os.path.exists(folder_path):
                print("❌ Folder not found")
                return None
            
            pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.pdf')]
            if not pdf_files:
                print("❌ No PDF files found in folder")
                return None
            
            print(f"📁 Found {len(pdf_files)} PDF files")
            for pdf_file in pdf_files[:5]:  # Show first 5 files
                print(f"   📄 {pdf_file}")
            if len(pdf_files) > 5:
                print(f"   ... and {len(pdf_files) - 5} more")
            
            return folder_path
            
        elif choice == "3":
            current_dir = os.getcwd()
            pdf_files = [f for f in os.listdir(current_dir) if f.lower().endswith('.pdf')]
            if not pdf_files:
                print("❌ No PDF files found in current directory")
                return None
            
            print(f"📁 Found {len(pdf_files)} PDF files in current directory")
            for pdf_file in pdf_files[:5]:  # Show first 5 files
                print(f"   📄 {pdf_file}")
            if len(pdf_files) > 5:
                print(f"   ... and {len(pdf_files) - 5} more")
            
            return current_dir
        
        else:
            print("❌ Invalid choice")
            return None

    def select_files_gui(self):
        """Select files using GUI dialog"""
        if not TKINTER_AVAILABLE:
            return self.select_files_console()
            
        try:
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            
            print("\n📤 GUI File Selection")
            print("=" * 40)
            print("Please select files using the dialog window...")
            
            # Ask user what they want to select
            choice = messagebox.askquestion(
                "Select Files", 
                "Do you want to select individual PDF files? \n\nClick 'Yes' for individual files\nClick 'No' to select a folder",
                icon='question'
            )
            
            if choice == 'yes':
                file_paths = filedialog.askopenfilenames(
                    title="Select PDF Files",
                    filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
                )
                
                if not file_paths:
                    root.destroy()
                    return None
                
                # Create directory for selected files
                upload_dir = os.path.join(self.temp_dir, "selected_pdfs")
                os.makedirs(upload_dir, exist_ok=True)
                
                # Copy selected files to temporary directory
                for file_path in file_paths:
                    filename = os.path.basename(file_path)
                    dest_path = os.path.join(upload_dir, filename)
                    shutil.copy2(file_path, dest_path)
                    print(f"✅ Added: {filename}")
                
                print(f"📁 Total files selected: {len(file_paths)}")
                root.destroy()
                return upload_dir
                
            else:
                folder_path = filedialog.askdirectory(
                    title="Select Folder Containing PDF Files"
                )
                
                if not folder_path:
                    root.destroy()
                    return None
                
                pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.pdf')]
                if not pdf_files:
                    messagebox.showerror("Error", "No PDF files found in selected folder")
                    root.destroy()
                    return None
                
                print(f"📁 Found {len(pdf_files)} PDF files in folder")
                for pdf_file in pdf_files[:5]:  # Show first 5 files
                    print(f"   📄 {pdf_file}")
                if len(pdf_files) > 5:
                    print(f"   ... and {len(pdf_files) - 5} more")
                
                root.destroy()
                return folder_path
                
        except Exception as e:
            print(f"❌ GUI selection failed: {e}")
            print("Falling back to console mode...")
            return self.select_files_console()

    def get_drive_folder_name(self, use_gui=True):
        """Get Drive folder name"""
        if use_gui and TKINTER_AVAILABLE:
            try:
                root = tk.Tk()
                root.withdraw()
                folder_name = simpledialog.askstring(
                    "Drive Folder Name",
                    "Enter Google Drive folder name:",
                    initialvalue="Processed_PDFs"
                )
                root.destroy()
                if folder_name:
                    return folder_name
            except:
                pass
        
        # Fallback to console input
        folder_name = input("Enter Google Drive folder name (default: 'Processed_PDFs'): ").strip()
        return folder_name if folder_name else "Processed_PDFs"

    def extract_text_from_pdf(self, pdf_path):
        """Extract text content from a PDF file"""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                text = ""
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                return text.strip()
        except Exception as e:
            print(f"❌ Error reading PDF {pdf_path}: {e}")
            return ""

    def extract_dates(self, text):
        """Extract all valid dates from text using regex patterns and date parsing"""
        date_patterns = [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
            r'\b\d{1,2}\s+(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{2,4}\b',
            r'\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{2,4}\b',
            r'\b\d{4}-\d{2}-\d{2}\b',
            r'\b\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{2,4}\b',
        ]

        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            flattened_matches = []
            for match in matches:
                if isinstance(match, tuple):
                    flattened_matches.extend(match)
                else:
                    flattened_matches.append(match)
            dates.extend(flattened_matches)

        valid_dates = []
        for date_str in dates:
            try:
                parsed_date = parser.parse(date_str, fuzzy=True)
                if 2000 <= parsed_date.year <= 2030:
                    valid_dates.append(parsed_date)
            except Exception:
                continue

        return sorted(valid_dates) if valid_dates else []

    def extract_document_type(self, text):
        """Identify the type of document based on keywords found in its text"""
        text_lower = text.lower()
        document_types = {
            'invoice': ['invoice', 'bill', 'payment', 'amount due', 'total', 'subtotal', 'balance'],
            'contract': ['contract', 'agreement', 'terms', 'clause', 'party', 'signature', 'effective date'],
            'report': ['report', 'analysis', 'findings', 'conclusion', 'summary', 'results', 'data'],
            'receipt': ['receipt', 'paid', 'thank you for your purchase', 'payment received', 'transaction'],
            'resume': ['resume', 'curriculum vitae', 'experience', 'skills', 'education', 'employment'],
            'proposal': ['proposal', 'project', 'scope', 'deliverables', 'budget', 'objectives'],
            'manual': ['manual', 'guide', 'instructions', 'how to', 'setup', 'installation'],
            'statement': ['statement', 'account summary', 'balance', 'transaction history'],
            'letter': ['dear', 'sincerely', 'yours truly', 'to whom it may concern']
        }

        scores = {}
        for doc_type, keywords in document_types.items():
            score = sum(1 for keyword in keywords if keyword in text_lower)
            if score > 0:
                scores[doc_type] = score

        if scores:
            return max(scores.items(), key=lambda x: x[1])[0]
        return 'document'

    def extract_parties(self, text):
        """Extract potential party names or entities from document text"""
        patterns = [
            r'between\s+([A-Za-z0-9\s,\.&]+)\s+and\s+([A-Za-z0-9\s,\.&]+)',
            r'client:\s*([A-Za-z0-9\s,\.&]+)',
            r'vendor:\s*([A-Za-z0-9\s,\.&]+)',
            r'company:\s*([A-Za-z0-9\s,\.&]+)',
            r'prepared for:\s*([A-Za-z0-9\s,\.&]+)',
            r'from:\s*([A-Za-z0-9\s,\.&]+)',
            r'to:\s*([A-Za-z0-9\s,\.&]+)',
            r'customer:\s*([A-Za-z0-9\s,\.&]+)',
            r'supplier:\s*([A-Za-z0-9\s,\.&]+)'
        ]

        parties = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    parties.extend([party.strip() for party in match if len(party.strip()) > 2])
                else:
                    if len(match.strip()) > 2:
                        parties.append(match.strip())

        cleaned_parties = []
        for party in parties:
            party = re.sub(
                r'\b(and|the|for|from|to|client|vendor|company|customer|supplier)\b',
                '', party, flags=re.IGNORECASE
            )
            party = party.strip(' ,.-')
            if party and len(party) > 2:
                cleaned_parties.append(party)

        return list(set(cleaned_parties))[:2]

    def extract_keywords(self, text, max_keywords=3):
        """Extract the most important keywords from text using simple frequency analysis"""
        from collections import Counter
        
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        stop_words = {
            'this', 'that', 'with', 'from', 'have', 'were', 'been', 'they',
            'which', 'their', 'will', 'would', 'should', 'could'
        }
        meaningful_words = [word for word in words if word not in stop_words]
        word_freq = Counter(meaningful_words)
        return [word for word, count in word_freq.most_common(max_keywords)]

    def generate_filename(self, text, original_filename):
        """Generate a meaningful and unique filename for a PDF based on its content"""
        doc_type = self.extract_document_type(text)
        dates = self.extract_dates(text)
        date_str = dates[-1].strftime("%Y-%m-%d") if dates else datetime.now().strftime("%Y%m%d")
        parties = self.extract_parties(text)

        filename_parts = [doc_type.capitalize(), date_str]

        if parties:
            party_names = "_".join([p.replace(" ", "_").replace(",", "") for p in parties[:2]])
            filename_parts.append(party_names)
        else:
            keywords = self.extract_keywords(text)
            if keywords:
                keyword_str = "_".join(keywords[:2])
                filename_parts.append(keyword_str)

        base_filename = "_".join(filename_parts)
        clean_filename = re.sub(r'[^\w\-_.]', '', base_filename)
        final_filename = f"{clean_filename}.pdf"

        if len(final_filename) > 100:
            final_filename = f"{doc_type.capitalize()}_{date_str}.pdf"

        if len(text.strip()) < 20:
            original_base = os.path.splitext(original_filename)[0]
            clean_original = re.sub(r'[^\w\-_.]', '', original_base)
            final_filename = f"{clean_original}_{date_str}.pdf"

        return final_filename

    def process_and_upload_to_drive(self, input_folder, drive_folder_name):
        """Process all PDF files and upload them to Google Drive"""
        if not os.path.exists(input_folder):
            print(f"❌ Input folder {input_folder} does not exist")
            return [], None

        pdf_files = [f for f in os.listdir(input_folder) if f.lower().endswith('.pdf')]

        if not pdf_files:
            print("❌ No PDF files found in the input folder")
            return [], None

        print(f"📁 Found {len(pdf_files)} PDF files to process")

        folder_id = self.create_drive_folder(drive_folder_name)
        if not folder_id:
            print("❌ Failed to create Drive folder")
            return [], None

        processed_files = []

        for pdf_file in pdf_files:
            print(f"\n📄 Processing: {pdf_file}")
            input_path = os.path.join(input_folder, pdf_file)

            text = self.extract_text_from_pdf(input_path)
            if not text:
                print(f"⚠️  Could not extract text from {pdf_file}, skipping...")
                continue

            print(f"   Extracted {len(text)} characters of text")

            new_filename = self.generate_filename(text, pdf_file)
            print(f"⬆️  Uploading to Drive as: {new_filename}")
            result = self.upload_to_drive(input_path, new_filename, folder_id)

            if result:
                processed_files.append({
                    'original_name': pdf_file,
                    'new_name': new_filename,
                    'drive_id': result.get('id'),
                    'drive_link': result.get('webViewLink'),
                    'document_type': self.extract_document_type(text),
                    'file_size': os.path.getsize(input_path)
                })
                print(f"✅ Successfully uploaded: {new_filename}")
            else:
                print(f"❌ Failed to upload: {pdf_file}")

        return processed_files, folder_id

    def upload_to_drive(self, file_path, new_filename, folder_id=None):
        """Upload a PDF file to Google Drive"""
        if not self.drive_service:
            print("❌ Drive service not initialized.")
            return None
        
        try:
            file_metadata = {
                'name': new_filename,
                'mimeType': 'application/pdf'
            }
            
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            media = MediaFileUpload(file_path, mimetype='application/pdf')
            file = self.drive_service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, webViewLink, size'
            ).execute()
            
            return file
        
        except Exception as e:
            print(f"❌ Error uploading to Drive: {e}")
            return None

    def create_drive_folder(self, folder_name):
        """Create a folder in Google Drive or use existing one"""
        if not self.drive_service:
            print("❌ Drive service not initialized.")
            return None

        try:
            query = (
                f"name='{folder_name}' and "
                f"mimeType='application/vnd.google-apps.folder' and "
                f"trashed=false"
            )
            results = self.drive_service.files().list(
                q=query,
                fields='files(id, name)'
            ).execute()
            
            folders = results.get('files', [])
            
            if folders:
                folder_id = folders[0]['id']
                print(f"✅ Using existing Drive folder: {folder_name}")
                return folder_id

            folder_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }

            folder = self.drive_service.files().create(
                body=folder_metadata,
                fields='id, name'
            ).execute()

            print(f"✅ Created Drive folder: {folder.get('name')}")
            return folder.get('id')

        except Exception as e:
            print(f"❌ Error creating folder {folder_name}: {e}")
            return None

    def show_completion_message(self, processed_files, folder_name, folder_id):
        """Show completion message"""
        print("\n🎉 PDF Processing Complete!")
        print("=" * 50)
        print(f"📄 Files processed: {len(processed_files)}")
        print(f"📁 Drive folder: {folder_name}")
        print(f"🔗 Folder ID: {folder_id}")
        print(f"🌐 Access at: https://drive.google.com/drive/folders/{folder_id}")
        
        if TKINTER_AVAILABLE:
            try:
                root = tk.Tk()
                root.withdraw()
                messagebox.showinfo(
                    "Processing Complete! 🎉",
                    f"Successfully processed {len(processed_files)} files!\n\n"
                    f"Drive folder: {folder_name}\n"
                    f"Files are now available in your Google Drive."
                )
                root.destroy()
            except:
                pass


def main():
    """Main function to orchestrate the entire PDF processing workflow"""
    print("🚀 Automated PDF Processor - VS Code Version")
    print("=" * 60)
    
    # Display mode information
    if TKINTER_AVAILABLE:
        print("✅ GUI mode available")
    else:
        print("⚠️  Console mode only (Tkinter not available)")
    
    # Initialize processor
    processor = PDFProcessor()
    
    # Step 1: Authenticate with Google Drive
    print("\n🔐 Step 1: Google Drive Authentication")
    print("-" * 40)
    drive_authenticated = processor.authenticate_drive()
    if not drive_authenticated:
        print("❌ Google Drive authentication failed. Exiting.")
        return
    
    # Step 2: Select input method
    print("\n📁 Step 2: Select PDF Files")
    print("-" * 40)
    
    if TKINTER_AVAILABLE:
        print("Choose input method:")
        print("1. Use GUI file dialog (recommended)")
        print("2. Use console input")
        
        choice = input("Enter choice (1 or 2, default: 1): ").strip()
        use_gui = choice != "2"
    else:
        use_gui = False
        print("Using console input mode...")
    
    # Select files
    if use_gui:
        input_folder = processor.select_files_gui()
    else:
        input_folder = processor.select_files_console()
    
    if not input_folder:
        print("❌ Failed to select files. Exiting.")
        return
    
    # Step 3: Get Drive folder name
    print("\n📂 Step 3: Configure Google Drive Destination")
    print("-" * 40)
    drive_folder_name = processor.get_drive_folder_name(use_gui=use_gui)
    
    # Step 4: Process and upload to Drive
    print("\n🔄 Step 4: Processing and Uploading to Google Drive")
    print("-" * 40)
    processed_files, folder_id = processor.process_and_upload_to_drive(input_folder, drive_folder_name)
    
    if not processed_files:
        print("❌ No files were successfully processed and uploaded.")
        return
    
    # Display results
    print("\n📋 Uploaded Files Summary:")
    print("-" * 50)
    for i, file_info in enumerate(processed_files, 1):
        file_size_kb = file_info['file_size'] / 1024
        print(f"{i}. {file_info['original_name']}")
        print(f"   → {file_info['new_name']}")
        print(f"   📝 Type: {file_info['document_type'].upper()}")
        print(f"   📊 Size: {file_size_kb:.1f} KB")
        if file_info.get('drive_link'):
            print(f"   🔗 View: {file_info['drive_link']}")
        print()
    
    # Show completion message
    processor.show_completion_message(processed_files, drive_folder_name, folder_id)
    
    # Cleanup
    try:
        shutil.rmtree(processor.temp_dir)
        print("🧹 Cleaned up temporary files")
    except:
        pass


def check_drive_files(folder_name="Processed_PDFs"):
    """Check and list PDF files in a specified Google Drive folder"""
    try:
        processor = PDFProcessor()
        if not processor.authenticate_drive():
            return
        
        service = processor.drive_service
        
        # Find the folder
        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        folder_results = service.files().list(
            q=query,
            fields='files(id, name)'
        ).execute()
        folders = folder_results.get('files', [])
        
        if not folders:
            print(f"❌ Folder '{folder_name}' not found in Drive")
            return
        
        folder_id = folders[0]['id']
        
        # List PDF files in the folder
        query = f"'{folder_id}' in parents and mimeType='application/pdf' and trashed=false"
        results = service.files().list(
            q=query,
            fields="files(id, name, createdTime, size, webViewLink)",
            orderBy="createdTime desc"
        ).execute()
        
        items = results.get('files', [])
        
        if not items:
            print(f'No PDF files found in folder "{folder_name}".')
        else:
            print(f'📁 Files in Drive folder "{folder_name}":')
            for item in items:
                size = f"({int(item.get('size', 0))/1024:.1f} KB)" if item.get('size') else ""
                print(f"• {item['name']} {size}")
                print(f"  🔗 {item.get('webViewLink')}")
                
    except Exception as e:
        print(f"Error checking Drive files: {e}")


def setup_instructions():
    """Display setup instructions for Google Drive API"""
    print("🔧 Google Drive API Setup Instructions")
    print("=" * 60)
    print("1. Go to: https://console.cloud.google.com/")
    print("2. Create a new project or select existing one")
    print("3. Enable Google Drive API:")
    print("   - Go to 'APIs & Services' > 'Library'")
    print("   - Search for 'Google Drive API'")
    print("   - Click 'Enable'")
    print("4. Create OAuth 2.0 credentials:")
    print("   - Go to 'APIs & Services' > 'Credentials'")
    print("   - Click 'Create Credentials' > 'OAuth 2.0 Client IDs'")
    print("   - Application type: 'Desktop Application'")
    print("   - Name: 'PDF Processor'")
    print("   - Click 'Create'")
    print("5. Download the credentials:")
    print("   - Click the download icon next to your new OAuth 2.0 Client ID")
    print("   - Save the file as 'credentials.json' in this directory")
    print("6. Run the script again")
    print("=" * 60)


# Run the main function when the script is executed directly
if __name__ == "__main__":
    # Check if credentials file exists
    if not os.path.exists('credentials.json'):
        print("❌ 'credentials.json' file not found.")
        setup_instructions()
        if TKINTER_AVAILABLE:
            try:
                root = tk.Tk()
                root.withdraw()
                messagebox.showinfo(
                    "Setup Required", 
                    "credentials.json file not found.\n\nPlease check the console for setup instructions."
                )
                root.destroy()
            except:
                pass
    else:
        main()

print("\n💡 To check your processed files in Drive, run: check_drive_files('Your_Folder_Name')")
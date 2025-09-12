import os
import datetime
import sys # Import the sys module for command-line arguments
from PIL import Image
from PIL.ExifTags import TAGS

def get_date_taken(path):
    """
    Extracts the 'Date Taken' from image EXIF data.
    Returns a datetime object or None if not found/error.
    Prioritizes 'DateTimeOriginal', then 'DateTimeDigitized', then 'DateTime'.
    """
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if not exif:
                return None

            date_str = None
            # EXIF tag for 'DateTimeOriginal' is 0x9003 (or 36867)
            date_str = exif.get(0x9003)
            
            # If not found, try 'DateTimeDigitized' (EXIF tag 0x9004 or 36868)
            if not date_str:
                date_str = exif.get(0x9004)

            # If not found, try general 'DateTime' (EXIF tag 0x0132 or 306)
            if not date_str:
                date_str = exif.get(0x0132)

            if date_str:
                # EXIF date format is typically "YYYY:MM:DD HH:MM:SS"
                try:
                    return datetime.datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S')
                except ValueError:
                    print(f"  Warning: Malformed EXIF date format for {os.path.basename(path)}: '{date_str}'")
                    return None
    except Exception as e:
        # Catch broad exceptions like OSError for corrupted files, or Image.DecompressionBombError
        print(f"  Warning: Could not read EXIF data for {os.path.basename(path)}: {e}")
    return None

def rename_photos_in_folder(folder_path):
    """
    Renames image files in the given folder based on their EXIF 'Date Taken' timestamp.
    """
    # Normalize the path to handle cases like trailing slashes
    folder_path = os.path.abspath(folder_path)

    if not os.path.isdir(folder_path):
        print(f"Error: Folder '{folder_path}' does not exist.")
        return

    print(f"Processing photos in: {folder_path}")
    processed_count = 0
    skipped_count = 0
    error_count = 0

    # Define supported image extensions (case-insensitive)
    # Add more here if needed, e.g., '.png', '.tiff', '.heic' (HEIC might require additional libraries/steps)
    supported_extensions = ('.jpg', '.jpeg')

    for filename in os.listdir(folder_path):
        old_filepath = os.path.join(folder_path, filename)

        # Check if it's a file and has a supported extension
        if os.path.isfile(old_filepath) and filename.lower().endswith(supported_extensions):
            print(f"  - Checking '{filename}'...")
            date_taken = get_date_taken(old_filepath)

            if date_taken:
                # Format the date into YYYYMMDD_HHMMSS
                new_basename = date_taken.strftime('%Y%m%d_%H%M%S')
                
                # Get original file extension, convert to lowercase
                _, ext = os.path.splitext(filename)
                ext = ext.lower()
                
                new_filename = f"{new_basename}{ext}"
                target_filepath = os.path.join(folder_path, new_filename)

                # Handle collisions: if file already exists, append _1, _2, etc.
                counter = 0
                original_target_filepath = target_filepath # Store for comparison later
                while os.path.exists(target_filepath):
                    counter += 1
                    new_filename = f"{new_basename}_{counter}{ext}"
                    target_filepath = os.path.join(folder_path, new_filename)
                
                # Only rename if the new name is different from the original name
                # or if a collision was resolved by adding a suffix
                # We use os.path.normcase to compare paths robustly (case-insensitivity on Windows/macOS)
                if os.path.normcase(old_filepath) == os.path.normcase(target_filepath):
                    print(f"    Already correctly named or new name is the same: '{filename}'")
                    skipped_count += 1
                else:
                    try:
                        os.rename(old_filepath, target_filepath)
                        print(f"    Renamed '{filename}' to '{new_filename}'")
                        processed_count += 1
                    except OSError as e:
                        print(f"    Error renaming '{filename}' to '{new_filename}': {e}")
                        error_count += 1
            else:
                print(f"    Skipping '{filename}': No 'Date Taken' EXIF data found or could not be read.")
                skipped_count += 1
        else:
            # Skip directories or unsupported file types
            print(f"  - Skipping '{filename}': Not a supported image file or is a directory.")
            skipped_count += 1
    
    print("\n--- Summary ---")
    print(f"Total files processed: {processed_count}")
    print(f"Total files skipped: {skipped_count}")
    print(f"Total errors: {error_count}")
    print("-----------------")


if __name__ == "__main__":
    folder_path_to_process = None

    # Check if a command-line argument was provided
    if len(sys.argv) > 1:
        folder_path_to_process = sys.argv[1]
    else:
        # If no argument, ask the user for input
        folder_path_to_process = input("Enter the path to the folder containing your photos: ")

    if folder_path_to_process: # Ensure we actually have a path
        rename_photos_in_folder(folder_path_to_process)
    else:
        print("No folder path provided. Exiting.")

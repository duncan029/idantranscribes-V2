"""
Batch transcriber for processing multiple audio/video files.
"""

import os
import sys
from pathlib import Path
from transcriber import AudioTranscriber


def batch_transcribe(directory='.', pattern='*.mp3', output_dir='transcriptions', 
                     model_size='base', output_format='txt', language=None):
    """
    Transcribe all files matching pattern in directory.
    
    Args:
        directory: Directory to search for files
        pattern: File pattern (e.g., '*.mp3', '*.mp4', '*.wav')
        output_dir: Directory to save transcriptions
        model_size: Whisper model size
        output_format: Output format (txt, json, vtt, srt)
        language: Language code (optional)
    """
    directory = Path(directory)
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # Find files
    files = list(directory.glob(pattern))
    
    if not files:
        print(f"No files found matching pattern: {pattern}")
        return
    
    print(f"Found {len(files)} file(s) to transcribe\n")
    
    # Initialize transcriber once
    transcriber = AudioTranscriber(model_size=model_size, language=language)
    
    # Process each file
    completed = 0
    failed = 0
    
    for i, file_path in enumerate(files, 1):
        print(f"\n[{i}/{len(files)}] Processing: {file_path.name}")
        print("-" * 60)
        
        try:
            # Transcribe
            result = transcriber.transcribe(file_path)
            
            # Generate output path
            output_path = output_dir / f"{file_path.stem}.{output_format}"
            
            # Save
            transcriber.save_transcription(result, output_path, format=output_format)
            completed += 1
            
        except Exception as e:
            print(f"[ERROR] Error: {e}")
            failed += 1
    
    # Summary
    print("\n" + "="*60)
    print("BATCH TRANSCRIPTION COMPLETE")
    print("="*60)
    print(f"Total files: {len(files)}")
    print(f"Completed: {completed}")
    print(f"Failed: {failed}")
    print(f"Output directory: {output_dir.absolute()}")


def main():
    """Simple command-line interface for batch transcription."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Batch transcribe audio/video files')
    parser.add_argument('pattern', nargs='?', default='*.mp3', 
                       help='File pattern (e.g., *.mp3, *.mp4)')
    parser.add_argument('-d', '--directory', default='.', 
                       help='Directory to search (default: current directory)')
    parser.add_argument('-o', '--output-dir', default='transcriptions',
                       help='Output directory (default: transcriptions)')
    parser.add_argument('-m', '--model', default='base',
                       choices=['tiny', 'base', 'small', 'medium', 'large'])
    parser.add_argument('-f', '--format', default='txt',
                       choices=['txt', 'json', 'vtt', 'srt'])
    parser.add_argument('-l', '--language', help='Language code')
    
    args = parser.parse_args()
    
    batch_transcribe(
        directory=args.directory,
        pattern=args.pattern,
        output_dir=args.output_dir,
        model_size=args.model,
        output_format=args.format,
        language=args.language
    )


if __name__ == '__main__':
    main()

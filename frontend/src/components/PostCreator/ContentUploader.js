import React, { useCallback, useState, useEffect } from 'react';
import { useDropzone } from 'react-dropzone';
import { Box, Typography, Button, Paper, List, ListItem, ListItemText, IconButton } from '@mui/material';
import DeleteIcon from '@mui/icons-material/Delete';
import ImageOutlinedIcon from '@mui/icons-material/ImageOutlined';
import VideocamOutlinedIcon from '@mui/icons-material/VideocamOutlined';

const ContentUploader = ({ onFileChange }) => {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);

  const onDrop = useCallback(acceptedFiles => {
    // Only accept one file
    const newFile = acceptedFiles[0];
    if (newFile) {
      setFile(newFile);
      onFileChange(newFile); // Notify parent component
    }
  }, [onFileChange]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/*': ['.jpeg', '.png', '.gif', '.webp'],
      'video/*': ['.mp4', '.mov', '.avi', '.webm']
    },
    maxFiles: 1,
    noClick: true // We'll manually handle the click on the button
  });

  useEffect(() => {
    if (!file) {
      setPreview(null);
      return;
    }

    if (file.type.startsWith('image/')) {
      const objectUrl = URL.createObjectURL(file);
      setPreview(objectUrl);
      return () => URL.revokeObjectURL(objectUrl);
    } else if (file.type.startsWith('video/')) {
      // No direct video preview for dropzone, just show icon/name
      setPreview(null);
    }
  }, [file]);

  const handleRemoveFile = () => {
    setFile(null);
    onFileChange(null);
  };

  return (
    <Box>
      <Typography variant="h6" gutterBottom>Upload Content</Typography>
      <Paper
        variant="outlined"
        sx={{
          p: 3,
          textAlign: 'center',
          cursor: 'pointer',
          borderColor: isDragActive ? 'primary.main' : 'grey.400',
          borderWidth: 2,
          borderStyle: 'dashed',
          backgroundColor: isDragActive ? 'primary.light' : 'transparent',
          minHeight: 150,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          position: 'relative'
        }}
        {...getRootProps()}
      >
        <input {...getInputProps()} />
        {file ? (
          <List sx={{ width: '100%' }}>
            <ListItem
              secondaryAction={
                <IconButton edge="end" aria-label="delete" onClick={handleRemoveFile}>
                  <DeleteIcon />
                </IconButton>
              }
            >
              {file.type.startsWith('image/') ? <ImageOutlinedIcon sx={{ mr: 1 }} /> : <VideocamOutlinedIcon sx={{ mr: 1 }} />}
              <ListItemText
                primary={file.name}
                secondary={`${(file.size / 1024 / 1024).toFixed(2)} MB`}
              />
            </ListItem>
            {preview && file.type.startsWith('image/') && (
              <Box mt={2} sx={{ maxWidth: '100%', maxHeight: 200, overflow: 'hidden' }}>
                <img src={preview} alt="Preview" style={{ maxWidth: '100%', height: 'auto' }} />
              </Box>
            )}
          </List>
        ) : (
          <Box>
            <Typography variant="body1">
              Drag 'n' drop an image or video here, or
            </Typography>
            <Button variant="contained" sx={{ mt: 1 }} onClick={() => document.querySelector('input[type="file"]').click()}>
              Browse Files
            </Button>
            <Typography variant="caption" display="block" mt={1}>
              Max 1 file (JPEG, PNG, GIF, MP4, MOV, AVI, WEBM)
            </Typography>
          </Box>
        )}
      </Paper>
    </Box>
  );
};

export default ContentUploader;
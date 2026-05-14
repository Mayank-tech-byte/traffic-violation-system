import React from 'react';
import Navbar from '../components/Navbar';
import UploadForm from '../components/UploadForm';

const Upload = () => {
  return (
    <div className="pb-6">
      <Navbar title="Upload Video" />
      <div className="px-4 py-6 lg:px-6">
        <UploadForm />
      </div>
    </div>
  );
};

export default Upload;

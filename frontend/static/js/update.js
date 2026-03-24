function goToUpdate(destination, rowId) {
    const targetUrl = `/task-manager/update/${destination}/${rowId}`;
    window.location.href = targetUrl;
}